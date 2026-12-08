#!/usr/bin/env python3
"""Generate per-beat neural voiceovers via edge-tts, synthesize a warm editorial
ambient chord bed, master to -16 LUFS / -1.5 dBTP, and emit manifest.json with
exact scene and beat timestamps."""

from __future__ import annotations

import argparse
import array
import hashlib
import json
import math
import subprocess
import sys
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

try:
    import numpy as np
except ImportError:
    np = None

DEFAULT_VOICE = "en-US-AndrewMultilingualNeural"
DEFAULT_RATE = "+4%"
SAMPLE_RATE = 44100


def ffprobe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def make_silence_wav(duration: float, out_wav: Path) -> None:
    subprocess.check_call(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"anullsrc=r={SAMPLE_RATE}:cl=mono",
            "-t",
            f"{duration:.3f}",
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def synth_ambient_bed(total_sec: float, out_wav: Path, sr: int = SAMPLE_RATE) -> None:
    """Synthesize a clean, warm, whisper-quiet ambient chord bed (-26 dBFS peak)."""
    chords = [
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [130.81, 196.00, 246.94, 329.63],  # Cmaj7
        [146.83, 220.00, 261.63, 329.63],  # Dm7
        [116.54, 174.61, 220.00, 293.66],  # Bbmaj7
    ]
    bar_len = 7.5
    n = int(math.ceil((total_sec + 1.0) * sr))
    num_bars = int(math.ceil((total_sec + 1.0) / bar_len))

    if np is not None:
        t = np.arange(n, dtype=np.float64) / sr
        sig = np.zeros(n, dtype=np.float64)
        for b in range(num_bars):
            start_i = int(b * bar_len * sr)
            end_i = min(n, int((b + 1) * bar_len * sr))
            if start_i >= n:
                break
            seg_t = t[start_i:end_i] - (b * bar_len)
            length = len(seg_t)
            fade = min(int(1.2 * sr), max(1, length // 3))
            env = np.ones(length, dtype=np.float64)
            env[:fade] = 0.5 * (1 - np.cos(np.pi * np.linspace(0, 1, fade)))
            env[-fade:] = 0.5 * (1 + np.cos(np.pi * np.linspace(0, 1, fade)))
            chord_sig = np.zeros(length, dtype=np.float64)
            for fi, freq in enumerate(chords[b % len(chords)]):
                detune = 1.0 + (fi - 1.5) * 0.0006
                chord_sig += 0.65 * np.sin(2 * np.pi * freq * detune * seg_t)
                chord_sig += 0.12 * np.sin(2 * np.pi * (freq * 2.0) * seg_t)
            sig[start_i:end_i] += chord_sig * env

        sig *= 0.85 + 0.15 * np.sin(2 * np.pi * 0.18 * t)
        fi_n = min(int(1.5 * sr), max(1, n // 4))
        fo_n = min(int(2.5 * sr), max(1, n // 4))
        sig[:fi_n] *= np.linspace(0, 1, fi_n)
        sig[-fo_n:] *= np.linspace(1, 0, fo_n)
        peak = float(np.max(np.abs(sig))) or 1.0
        sig = (sig / peak) * 0.048
        pcm_bytes = np.int16(np.clip(sig, -1.0, 1.0) * 32767).tobytes()
    else:
        sig = [0.0] * n
        for b in range(num_bars):
            start_i = int(b * bar_len * sr)
            end_i = min(n, int((b + 1) * bar_len * sr))
            if start_i >= n:
                break
            length = end_i - start_i
            fade = min(int(1.2 * sr), max(1, length // 3))
            freqs = chords[b % len(chords)]
            for j in range(length):
                st = j / sr
                if j < fade:
                    env = 0.5 * (1.0 - math.cos(math.pi * j / fade))
                elif j >= length - fade:
                    rem = j - (length - fade)
                    env = 0.5 * (1.0 + math.cos(math.pi * rem / fade))
                else:
                    env = 1.0
                val = 0.0
                for fi, freq in enumerate(freqs):
                    detune = 1.0 + (fi - 1.5) * 0.0006
                    val += 0.65 * math.sin(2.0 * math.pi * freq * detune * st)
                    val += 0.12 * math.sin(2.0 * math.pi * (freq * 2.0) * st)
                sig[start_i + j] += val * env

        fi_n = min(int(1.5 * sr), max(1, n // 4))
        fo_n = min(int(2.5 * sr), max(1, n // 4))
        peak = 0.0
        for i in range(n):
            mod = 0.85 + 0.15 * math.sin(2.0 * math.pi * 0.18 * (i / sr))
            if i < fi_n:
                mod *= i / fi_n
            elif i >= n - fo_n:
                mod *= (n - i) / fo_n
            sig[i] *= mod
            peak = max(peak, abs(sig[i]))
        peak = peak or 1.0
        scale = (0.048 / peak) * 32767.0
        pcm = array.array("h", (max(-32767, min(32767, int(v * scale))) for v in sig))
        pcm_bytes = pcm.tobytes()

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm_bytes)


def normalize_scenes(raw: dict | list) -> tuple[dict, list[dict]]:
    if isinstance(raw, list):
        meta: dict = {}
        scenes = raw
    else:
        meta = raw
        scenes = raw.get("scenes", [])
    if not scenes:
        raise ValueError("scenes.json contains no scenes")

    normalized = []
    for idx, sc in enumerate(scenes):
        sc_id = sc.get("id") or f"s{idx + 1}"
        raw_beats = sc.get("beats")
        if raw_beats:
            beats = []
            for b_idx, b in enumerate(raw_beats):
                text = str(b["text"]).strip()
                if not text:
                    raise ValueError(f"Empty text in scene {sc_id} beat {b_idx}")
                beats.append(
                    {
                        "id": b.get("id") or f"b{b_idx + 1}",
                        "text": text,
                        "pause_before": float(b.get("pause_before", 0.0)),
                        "pause_after": float(b.get("pause_after", 0.0)),
                        "voice": b.get("voice"),
                        "rate": b.get("rate"),
                    }
                )
        else:
            text = str(sc.get("text", "")).strip()
            if not text:
                raise ValueError(f"Scene {sc_id} must provide 'beats' or 'text'")
            beats = [
                {
                    "id": "main",
                    "text": text,
                    "pause_before": 0.0,
                    "pause_after": 0.0,
                    "voice": sc.get("voice"),
                    "rate": sc.get("rate"),
                }
            ]

        default_pad = 1.4 if idx == len(scenes) - 1 else 0.65
        normalized.append(
            {
                "index": idx,
                "number": f"{idx + 1:02d}",
                "id": sc_id,
                "chapter": sc.get("chapter") or sc.get("title") or sc_id,
                "title": sc.get("title") or sc.get("chapter") or sc_id,
                "pad_after": float(sc.get("pad_after", default_pad)),
                "qa_time": sc.get("qa_time"),
                "beats": beats,
            }
        )
    return meta, normalized


def main() -> int:
    parser = argparse.ArgumentParser(description="Build mastered explainer narration and manifest.json")
    parser.add_argument("--scenes", required=True, help="Path to scenes.json")
    parser.add_argument("--work-dir", required=True, help="Working directory for audio/ and manifest.json")
    parser.add_argument("--voice", default=None, help=f"Override TTS voice (default: {DEFAULT_VOICE})")
    parser.add_argument("--rate", default=None, help=f"Override TTS rate (default: {DEFAULT_RATE})")
    parser.add_argument("--workers", type=int, default=6, help="Parallel TTS workers (default: 6)")
    parser.add_argument("--no-bed", action="store_true", help="Skip ambient chord bed")
    args = parser.parse_args()

    scenes_path = Path(args.scenes).resolve()
    work_dir = Path(args.work_dir).resolve()
    audio_dir = work_dir / "audio"
    cache_dir = audio_dir / "clips"
    pads_dir = audio_dir / "pads"
    cache_dir.mkdir(parents=True, exist_ok=True)
    pads_dir.mkdir(parents=True, exist_ok=True)

    raw = json.loads(scenes_path.read_text(encoding="utf-8"))
    meta, scenes = normalize_scenes(raw)

    voice = args.voice or meta.get("voice") or DEFAULT_VOICE
    rate = args.rate or meta.get("rate") or DEFAULT_RATE
    intro_pad = float(meta.get("intro_pad", 0.45))

    # Build flat beat jobs for parallel TTS generation with content-hash caching.
    jobs = []
    for sc in scenes:
        for b_idx, beat in enumerate(sc["beats"]):
            b_voice = beat["voice"] or voice
            b_rate = beat["rate"] or rate
            digest = hashlib.sha256(f"{b_voice}|{b_rate}|{beat['text']}".encode("utf-8")).hexdigest()[:12]
            mp3_path = cache_dir / f"{sc['number']}_{sc['id']}_b{b_idx + 1:02d}_{digest}.mp3"
            wav_path = cache_dir / f"{sc['number']}_{sc['id']}_b{b_idx + 1:02d}_{digest}.wav"
            jobs.append((sc["index"], b_idx, sc["id"], beat["id"], b_voice, b_rate, beat["text"], mp3_path, wav_path))

    def synth_one(job):
        s_idx, b_idx, sc_id, beat_id, b_voice, b_rate, text, mp3_path, wav_path = job
        reused = wav_path.exists() and wav_path.stat().st_size >= 4096
        if not reused:
            subprocess.check_call(
                [
                    "uvx",
                    "--from",
                    "edge-tts",
                    "edge-tts",
                    "--voice",
                    b_voice,
                    "--rate",
                    b_rate,
                    "--text",
                    text,
                    "--write-media",
                    str(mp3_path),
                ],
                stdout=subprocess.DEVNULL,
            )
            subprocess.check_call(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(mp3_path),
                    "-ar",
                    str(SAMPLE_RATE),
                    "-ac",
                    "1",
                    "-c:a",
                    "pcm_s16le",
                    str(wav_path),
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        dur = ffprobe_duration(wav_path)
        return (s_idx, b_idx), (wav_path, dur, reused)

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        results = dict(pool.map(synth_one, jobs))

    concat_files: list[Path] = []
    cursor = 0.0
    if intro_pad > 0:
        intro_wav = pads_dir / "00_intro.wav"
        make_silence_wav(intro_pad, intro_wav)
        concat_files.append(intro_wav)
        cursor = intro_pad

    pad_counter = 0

    def add_pad(seconds: float, tag: str) -> None:
        nonlocal cursor, pad_counter
        if seconds <= 0.005:
            return
        pad_counter += 1
        pad_wav = pads_dir / f"pad_{pad_counter:03d}_{tag}.wav"
        make_silence_wav(seconds, pad_wav)
        concat_files.append(pad_wav)
        cursor += seconds

    manifest_scenes = []
    reused_count = 0
    for sc in scenes:
        sc_start = 0.0 if sc["index"] == 0 else cursor
        sc_voice_start = None
        sc_voice_end = cursor
        beat_entries = []

        for b_idx, beat in enumerate(sc["beats"]):
            wav_path, dur, reused = results[(sc["index"], b_idx)]
            if reused:
                reused_count += 1
            b_start = sc_start if (sc["index"] == 0 and b_idx == 0) else cursor
            add_pad(beat["pause_before"], f"{sc['id']}_{beat['id']}_pre")
            b_voice_start = cursor
            if sc_voice_start is None:
                sc_voice_start = b_voice_start
            concat_files.append(wav_path)
            cursor += dur
            b_voice_end = cursor
            sc_voice_end = b_voice_end
            add_pad(beat["pause_after"], f"{sc['id']}_{beat['id']}_post")
            b_end = cursor

            beat_entries.append(
                {
                    "index": b_idx,
                    "id": beat["id"],
                    "text": beat["text"],
                    "start": round(b_start, 3),
                    "voice_start": round(b_voice_start, 3),
                    "voice_end": round(b_voice_end, 3),
                    "end": round(b_end, 3),
                    "duration": round(b_end - b_start, 3),
                }
            )

        add_pad(sc["pad_after"], f"{sc['id']}_after")
        sc_end = cursor
        if beat_entries:
            beat_entries[-1]["end"] = round(sc_end, 3)
            beat_entries[-1]["duration"] = round(sc_end - beat_entries[-1]["start"], 3)

        entry = {
            "index": sc["index"],
            "number": sc["number"],
            "id": sc["id"],
            "chapter": sc["chapter"],
            "title": sc["title"],
            "text": " ".join(b["text"] for b in sc["beats"]),
            "start": round(sc_start, 3),
            "voice_start": round(sc_voice_start if sc_voice_start is not None else sc_start, 3),
            "voice_end": round(sc_voice_end, 3),
            "end": round(sc_end, 3),
            "duration": round(sc_end - sc_start, 3),
            "beats": beat_entries,
        }
        if sc["qa_time"] is not None:
            entry["qa_time"] = float(sc["qa_time"])
        manifest_scenes.append(entry)

    concat_txt = audio_dir / "concat.txt"
    concat_txt.write_text(
        "\n".join(f"file '{str(p).replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}'" for p in concat_files),
        encoding="utf-8",
    )
    voice_raw = audio_dir / "voice_concat.wav"
    subprocess.check_call(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_txt),
            "-c:a",
            "pcm_s16le",
            str(voice_raw),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    total_dur = ffprobe_duration(voice_raw)
    final_m4a = audio_dir / "narration_master.m4a"

    if args.no_bed:
        subprocess.check_call(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(voice_raw),
                "-af",
                "highpass=f=75,acompressor=threshold=-18dB:ratio=2.5:attack=10:release=120,loudnorm=I=-16:TP=-1.5:LRA=11",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                str(SAMPLE_RATE),
                "-ac",
                "2",
                str(final_m4a),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    else:
        bed_wav = audio_dir / "ambient_bed.wav"
        synth_ambient_bed(total_dur, bed_wav, sr=SAMPLE_RATE)
        subprocess.check_call(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(voice_raw),
                "-i",
                str(bed_wav),
                "-filter_complex",
                "[0:a]highpass=f=75,acompressor=threshold=-18dB:ratio=2.5:attack=10:release=120[v];"
                "[1:a]lowpass=f=1800,volume=0.85[b];"
                "[v][b]amix=inputs=2:duration=first:dropout_transition=2,"
                "loudnorm=I=-16:TP=-1.5:LRA=11[out]",
                "-map",
                "[out]",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                str(SAMPLE_RATE),
                "-ac",
                "2",
                str(final_m4a),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    final_dur = ffprobe_duration(final_m4a)
    manifest = {
        "title": meta.get("title", ""),
        "subtitle": meta.get("subtitle", ""),
        "voice": voice,
        "rate": rate,
        "total_duration": round(final_dur, 3),
        "audio_path": str(final_m4a),
        "scenes": manifest_scenes,
    }
    manifest_path = work_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(
        f"Master audio: {final_m4a} ({final_dur:.2f}s, {len(manifest_scenes)} scenes, "
        f"{len(jobs)} beats, {reused_count} cached)"
    )
    print(f"Manifest:     {manifest_path}")
    for m in manifest_scenes:
        print(
            f"  {m['number']} {m['id']:18s} {m['start']:6.2f}s -> {m['end']:6.2f}s "
            f"({m['duration']:5.2f}s, {len(m['beats'])} beat{'s' if len(m['beats']) != 1 else ''})"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
