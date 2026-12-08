---
name: explainer-video
description: Create voiced 1080p motion-graphics explainer videos from an article, Postplan, report, or dossier. Use when turning written analysis into a narrated warm-paper editorial MP4 with animated scenes, synced captions, ambient chord bed, and emphasis choreography.
---

# Explainer video

Turn a written report, Postplan, audit, or dossier into a voiced 1920x1080 30fps editorial motion-graphics MP4. Warm-paper aesthetic, neural narration with an ambient chord bed mastered to broadcast loudness, bespoke animated scenes, and deliberate emphasis on the points that matter.

Scripts and starter files live inside this skill directory (`~/.agents/skills/explainer-video/`). Put per-video working files in a scratch directory and write the finished MP4 where the user expects it.

## Explanation depth and emphasis

A good explainer does not race through numbers. Listeners absorb logic when every claim has room to land and the screen directs their eyes to the exact element being spoken about.

- **Pair every headline number with its mechanism and an example.** State the figure, explain why it happens in plain language, and ground it in one concrete example or analogy before moving on.
- **Script deliberate vocal emphasis.** Split each scene in `scenes.json` into `beats`. Place a `pause_before` of `0.35` to `0.5` seconds immediately before a punchline number or verdict so the pause is real silence in the audio track. Alternate short verdict sentences with measured explanation sentences, and signpost the decisive point directly ("Here is the number that matters.").
- **Choreograph visual emphasis to beat timestamps.** Sync progressive reveals to `beatRev(sc, beatIdx, t)` instead of dumping the whole layout on frame 1. While a beat discusses one card, bar, or callout, spotlight it with `.is-focused` and dim neighboring elements with `.is-dimmed` (`opacity: 0.4`). Draw SVG threshold lines, rings, or pointer arrows directly onto the critical bar or metric.
- **Write for the ear, then apply `unslop`.** Write spoken phrasing that Edge TTS reads cleanly: spell out awkward symbols, avoid slashes or raw code paths in narration, and cut filler or AI phrasing from both narration and on-screen headlines.

## Workflow

### 1. Plan the story and emphasis map

Read the source material and map 6 to 10 scenes in decision order: opening verdict, core mechanism, supporting evidence, concrete failure or comparison, and execution plan.

For each scene, decide:
- One bespoke visual archetype from [references/visual-system.md](references/visual-system.md) (KPI count-up cards, proportional funnel, horizontal bar race, split comparison, SVG chart, before/after card diff, live UI mockup, or sequential roadmap). Every beat gets a purposeful visual rather than a generic bullet slide.
- The `beats` sequence inside the scene: setup beat, mechanism beat, concrete example beat, and punchline beat with `pause_before`.
- Which element is spotlighted during each beat and which elements dim.

Done when every scene has a headline conclusion, a chosen visual archetype, its sub-beats, and its spotlight target.

### 2. Write `scenes.json` and generate mastered audio

Write `<work-dir>/scenes.json` following this schema:

```json
{
  "title": "Short Broadcast Title",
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

Use `rate` between `+4%` and `+5%` and `pad_after: 1.4` on the final scene. Generate per-beat neural TTS (`uvx --from edge-tts edge-tts`), the warm ambient chord bed, `-16 LUFS / -1.5 dBTP` mastered AAC audio, and exact scene and beat timings in `manifest.json`:

```bash
python3 ~/.agents/skills/explainer-video/scripts/build_audio.py \
  --scenes <work-dir>/scenes.json \
  --work-dir <work-dir>
```

The script hashes each beat's `(voice, rate, text)` so reruns only regenerate edited beats.

Done when `manifest.json` and `audio/narration_master.m4a` exist and the printed scene durations match your pacing target.

### 3. Author `scene_player.html`

Read [references/visual-system.md](references/visual-system.md) for exact tokens, typography scale, scene archetypes, and emphasis primitives. Copy [assets/scene_shell.html](assets/scene_shell.html) to `<work-dir>/scene_player.html` and implement one renderer per scene ID inside `RENDERERS`.

Keep these invariants in `scene_player.html`:
- Canvas locked to `1920x1080` on warm editorial paper `#FAF9F5` with `Newsreader`, `Inter`, and `JetBrains Mono` tabular figures.
- Top accent progress rail, numbered chapter pills matching `kickerFor(sc, label)` (`01..0N`), live timer, and bottom dark caption pill synced to the active beat.
- Zero external runtime dependencies beyond Google Fonts (which the renderer awaits via `document.fonts.ready`).

Done when every scene in `scenes.json` has a matching renderer in `RENDERERS` with progressive beat reveals and spotlight emphasis wired to `activeBeat(sc, t)`.

### 4. Run the visual QA gate on stills

Render keyframe PNGs before encoding video. Use `--stills` for one still per scene, or add `--still-beats` to inspect every emphasis beat inside multi-beat scenes:

```bash
node ~/.agents/skills/explainer-video/scripts/render_video.mjs \
  --work-dir <work-dir> \
  --stills
```

Inspect every generated PNG visually. Check:
- Zero text clipping, card overflow, or overlap with the header or bottom caption bar.
- Chapter pill numbers match each slide kicker (`01..0N`).
- Every chart label, axis value, and callout arrow reads cleanly at 1080p.
- Spotlighted elements stand out clearly while dimmed siblings stay readable.
- Zero browser console or page errors printed by the script.

Fix any defect in `scene_player.html` and re-run `--stills` until every frame passes.

Done when every scene still has been inspected and passed with zero visual or console defects.

### 5. Render the 1080p MP4 at full speed

Elhaam authorized a standing high-utilization render posture specifically for `explainer-video` renders, overriding the default 50% `laptop-compute-caps` limit. Render as fast as possible using parallel per-scene workers across ~80% to 85% of logical CPUs while reserving 2 to 3 logical CPUs and safe RAM headroom so the laptop stays responsive and never enters swap or OOM.

`render_video.mjs` applies this parallel budget by default (auto-sizing concurrent Chrome + `ffmpeg` scene workers from logical CPU count and `MemAvailable`, leaving 2 to 3 CPUs and at least 4 GiB RAM free):

```bash
node ~/.agents/skills/explainer-video/scripts/render_video.mjs \
  --work-dir <work-dir> \
  --out <output.mp4>
```

Check `free -h` first if other heavy jobs are already running; pass `--workers N` if you need to trim concurrency further, or fall back to single-stream encoding through `~/.agents/skills/laptop-compute-caps/scripts/capped.sh -- node ... --single` only when the user explicitly asks to throttle.

Done when the script exits 0 and prints the post-render `ffprobe` and decode verification receipt.

### 6. Verify and deliver

`render_video.mjs` automatically verifies the finished MP4 with `ffprobe` (1920x1080 `h264` `yuv420p` video + `aac` audio, duration match) and runs a midpoint decode check. Confirm those checks passed, then deliver the video:
- In T3 Code, embed the MP4 inline with Markdown image syntax using its absolute path: `![Explainer title](/abs/path/to/video.mp4)`.
- Include a concise summary of runtime, scene count, and where the output file lives.

Done when the verified MP4 is embedded or handed over at its absolute path.
