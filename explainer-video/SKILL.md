---
name: explainer-video
description: Create voiced 1080p motion-graphics explainer videos from articles, reports, Postplans, or dossiers. Use when turning written analysis into a narrated MP4 with beat-synced animated scenes and captions.
disable-model-invocation: true
---

# Explainer video

Turn a written report, article, Postplan, audit, or dossier into a voiced 1920x1080 30fps motion-graphics MP4 with mastered neural narration, beat-synced visuals and captions, and verified video output.

Scripts and the unstyled player harness live in `~/.agents/skills/explainer-video/`. Put per-video working files in a scratch directory and write the final MP4 where the user expects it.

## Visual direction

Design a cohesive visual system fresh for each video so the look fits the subject, audience, and tone. Pick palette, typography, layout, caption presentation, visual forms, and motion language for the piece at hand. Vary visual compositions across adjacent scenes so every claim gets a visual matched to its point.

## Narrative and emphasis

Listeners absorb an argument when each claim has room to land and the visual directs attention to what the narrator names.

- **Pair headline numbers with mechanism and example.** State the figure, explain why it happens in plain speech, and ground it in one concrete example or analogy before moving on.
- **Script deliberate vocal pauses.** Split each scene in `scenes.json` into `beats`. Add a `pause_before` of `0.35` to `0.5` seconds right before a decisive number or verdict so the pause is real silence in the audio track. Alternate short verdict lines with measured explanation lines, and signpost the decisive point directly.
- **Sync visual reveals and focus to beats.** Reveal elements and shift visual focus on `manifest.json` beat timestamps as the narrator reaches each point. Return focus to the full composition on overview and closing beats.
- **Write for the ear, then apply `unslop`.** Spell out symbols Edge TTS misreads, keep raw slashes and file paths out of spoken lines, keep on-screen copy scannable, and cut filler or AI phrasing from both narration and on-screen text.

## Workflow

### 1. Plan scenes and beats

Read the source material and map 6 to 10 scenes in decision order: opening verdict, core mechanism, supporting evidence, concrete comparison or failure, and action plan.

For each scene, decide:
- The headline takeaway and visual concept fitted to that claim.
- The ordered `beats` inside the scene: setup, mechanism, concrete example, and punchline with `pause_before`.
- Which element receives focus during each beat.

Done when every scene has a headline conclusion, ordered beats, a visual concept, and per-beat focus targets.

### 2. Write `scenes.json` and build mastered audio

Write `<work-dir>/scenes.json` following this schema:

```json
{
  "title": "Short Title",
  "subtitle": "Date or Scope",
  "voice": "en-US-AndrewMultilingualNeural",
  "rate": "+4%",
  "intro_pad": 0.45,
  "scenes": [
    {
      "id": "s1_verdict",
      "chapter": "Verdict",
      "title": "The verdict",
      "pad_after": 0.65,
      "beats": [
        { "id": "claim", "text": "Opening verdict sentence." },
        { "id": "why", "text": "Plain-language mechanism and concrete example." },
        { "id": "stat", "pause_before": 0.4, "text": "Here is the number that matters. Eighty-five percent went to dead jobs." }
      ]
    }
  ]
}
```

Use `rate` between `+4%` and `+5%`, and `pad_after: 1.4` on the final scene. Generate per-beat neural TTS via `uvx --from edge-tts edge-tts`, mix the ambient chord bed or pass `--no-bed` to skip it, master to `-16 LUFS / -1.5 dBTP` AAC, and emit exact scene and beat timings in `manifest.json`:

```bash
python3 ~/.agents/skills/explainer-video/scripts/build_audio.py \
  --scenes <work-dir>/scenes.json \
  --work-dir <work-dir>
```

The script hashes each beat's `(voice, rate, text)` so reruns only regenerate edited beats.

Done when `manifest.json` and `audio/narration_master.m4a` exist and the printed scene durations match your pacing target.

### 3. Build `scene_player.html`

Write `<work-dir>/scene_player.html` with a visual system designed for this video. Copy the unstyled technical harness [assets/scene_shell.html](assets/scene_shell.html) if you want starter `manifest.json` timing helpers (`activeScene`, `activeBeat`, `beatProgress`, `captionSlice`), or author the file directly against the runtime contract below.

Runtime contract expected by `render_video.mjs`:
- **Fixed 1080p frame.** Lock the document to `1920x1080` with `overflow: hidden`. Chromium renders with viewport `1920x1080` and `deviceScaleFactor: 1`.
- **Required globals.** Expose `window.initVideo(manifest)` and `window.renderAt(t)`. The renderer loads `file://<work-dir>/scene_player.html`, waits for `networkidle` and `document.fonts.ready`, calls `window.initVideo(manifest)` once, then calls `window.renderAt(t)` with timestamp `t` in seconds from `0` to `manifest.total_duration`.
- **Deterministic random-access frames.** Compute every visual state purely from `(manifest, t)` inside `window.renderAt(t)`. Both `--stills` and parallel scene workers jump directly to arbitrary timestamps without rendering earlier frames, so drive motion from `t` instead of CSS animations, CSS transitions, or `requestAnimationFrame`.
- **Manifest schema.** `manifest` supplies `title`, `subtitle`, `total_duration`, and `scenes[]`. Each scene provides `index`, `number`, `id`, `chapter`, `title`, `text`, `start`, `voice_start`, `voice_end`, `end`, `duration`, and `beats[]`, where each beat provides `index`, `id`, `text`, `start`, `voice_start`, `voice_end`, `end`, and `duration`.
- **Self-contained runtime.** Keep external runtime dependencies limited to web fonts awaited through `document.fonts.ready`. Any `console.error` or uncaught page error fails the render.
- **Beat-synced visuals and captions.** Tie element reveals, focus shifts, and readable captions to the active beat window, holding captions clean during `pause_before` silence.

Done when `<work-dir>/scene_player.html` satisfies the runtime contract and renders every scene in `scenes.json` with beat-synced visuals and captions.

### 4. Run visual QA on stills

Render keyframe PNGs before encoding video. Pass `--stills` for one still per scene, or `--still-beats` to inspect every beat inside multi-beat scenes:

```bash
node ~/.agents/skills/explainer-video/scripts/render_video.mjs \
  --work-dir <work-dir> \
  --stills
```

Inspect every generated PNG visually. Verify:
- Zero text clipping, overflow, or colliding layers across the 1920x1080 frame.
- All headlines, labels, data values, callouts, and captions read cleanly at 1080p with clear contrast.
- Any scene numbering, progress indicator, or chapter cue matches the active scene.
- Active focus elements stand out clearly while secondary elements stay readable.
- Zero browser console or page errors printed by the script.

Fix defects in `scene_player.html` and rerun `--stills` until every frame passes.

Done when every still has been inspected and passes with zero visual or console defects.

### 5. Render the 1080p MP4

Offload Chromium and `ffmpeg` rendering to a Google Colab GPU whenever `~/.local/bin/colab` is available, instead of burning local CPU and software WebGL cycles or writing multi-gigabyte intermediate streams to the laptop NVMe SSD.

#### Preferred path: Google Colab GPU offload

1. Get a GPU runtime through the [colab-gateway](../colab-gateway/SKILL.md) (never `colab new` directly). It queues behind other jobs and reuses a warm runtime when one is free:
   ```bash
   colab-gate acquire --job explainer-render --gpu-order L4,G4,T4 --json   # -> session S, lease L
   ```
   Exit 75 means you are queued: rerun with `--ticket <T>` to keep your place.
2. Upload the minimal render bundle consisting of `scene_player.html`, `manifest.json`, `audio/narration_master.m4a`, and `~/.agents/skills/explainer-video/scripts/render_video.mjs` via `colab upload -s "$S" <local> <remote>`, or as a tarball extracted on the VM.
3. Run the render on the Colab GPU with `--gpu`, which probes `h264_nvenc` and falls back to `libx264` if unavailable:
   ```bash
   ~/.local/bin/colab exec -s "$S" --timeout 0 \
     '!node /content/render_video.mjs --work-dir /content/work --out /content/out.mp4 --gpu'
   ```
4. Download the verified MP4 and hand the runtime back (the gateway keeps it warm for the next job; never `colab stop`):
   ```bash
   ~/.local/bin/colab download -s "$S" /content/out.mp4 <output.mp4>
   colab-gate release --lease "$L"
   ```

#### Local fallback

When `colab-gate estimate` says local is faster, or Colab is offline, run through `capped.sh` and stage working files in RAM at `/dev/shm` so the NVMe SSD stays protected by the 35 GiB free-space floor, cgroup v2 I/O throttling, and CPU, RAM, and thermal caps:

```bash
~/.agents/skills/laptop-compute-caps/scripts/capped.sh -- \
  node ~/.agents/skills/explainer-video/scripts/render_video.mjs \
    --work-dir /dev/shm/explainer-<slug> \
    --out <output.mp4>
```

- `render_video.mjs` stages parallel `chunks/` in `/dev/shm` automatically when at least `2 GiB` is free there. Override with `--stage-dir <dir>`. It deletes the auto-created staging directory after muxing so only the final MP4 writes to the SSD.
- When `<work-dir>` lives in `/dev/shm/explainer-<slug>`, delete it after verifying `<output.mp4>`.
- Pass `--workers N` or `--single` to lower concurrency while sharing the laptop.

Done when the script exits 0 and prints the post-render `ffprobe` and decode verification receipt.

### 6. Verify and deliver

`render_video.mjs` verifies the finished MP4 with `ffprobe`, checking for `1920x1080` `h264` `yuv420p` video, `aac` audio, and duration match, then runs a midpoint decode check. Confirm those checks passed, then deliver the video:
- In T3 Code, embed the MP4 inline with Markdown image syntax using its absolute path: `![Explainer title](/abs/path/to/video.mp4)`.
- Include a concise summary of runtime, scene count, and output path.

Done when the verified MP4 is embedded or handed over at its absolute path.
