---
name: away-mode-max-compute
description: Auto-detect when Elhaam is away from the laptop (screen locked, display off, phone prompt, idle keyboard, or Nightwatch awake) and switch heavy jobs from 60% CPU / 70% RAM caps to full max-compute local parallelism or Google Colab GPUs. Use before throttling any heavy compute, build, render, transcription, or batch job.
---

# Away-mode max compute

**Live state comes from `machine-truth`.** Before reporting or acting on whether a render, heavy job or `capped-*` scope is running, frozen, idle or on which GPU, run `evidence -- machine-truth` and cite it. ps state, process age and job names don't show liveness.

When Elhaam is away from the desk, do not let heavy work crawl under interactive 60% CPU / 70% RAM caps. Use the machine's full headroom or Google Colab GPUs so results land fast, without cutting depth or quality.

## Check presence first

Run the read-only detector before choosing a compute budget:

```bash
python3 ~/.agents/skills/away-mode-max-compute/scripts/detect_away.py --short
```

Add `--exit-code` for shell branching (exits `0` only when max-compute is safe and active), or omit `--short` for full JSON telemetry.

Act on `tier=...` / `recommended=...` (the progressive away-mode curve):

| State | Tier | CPU budget | RAM cap | `recommended` |
| --- | --- | --- | --- | --- |
| Active, mic/dictation active (within 90 s), or unlocked idle `< 15 min` (`< 900 s`) | `capped_60` | `60%` (`<= floor(nproc * 0.60)`) | `70%` | `capped` |
| Unlocked idle `15–20 min` (`900 s <= idle < 1200 s`) | `ramp_70` | `70%` (`floor(nproc * 0.70)`) | `75%` | `ramp_70` |
| Unlocked idle `20–25 min` (`1200 s <= idle < 1500 s`) | `ramp_85` | `85%` (`floor(nproc * 0.85)`) | `80%` | `ramp_85` |
| **Screen locked** (immediately) OR unlocked idle `>= 25 min` (`1500 s+`) | `max_100` | `100%` (all CPUs) | `85%` | `max_compute` |
| Away, but thermal, disk, or battery guardrail is tripped | `throttled_away` | `50%` | `70%` | `throttled_away` |

**Instant snap-back on return:** `capped.sh` polls every **2 seconds**. The moment the screen unlocks with input, `GetIdletime < 5000 ms`, or mic/dictation becomes active, `taskset -acp` immediately snaps every PID/thread in `cgroup.procs` back down to `<= 60%` CPU without killing the job.

## Max-compute rules

1. **Use full local parallelism.** Scale threads and worker pools up to `nproc` (90 to 100% CPU, up to 85% RAM, `MemorySwapMax=0` so jobs never thrash swap). Fan out independent work across parallel workers or subagents instead of serializing it.
2. **Keep Nightwatch's thermal safety net wired.** Run heavy local jobs inside a `capped-*.scope` systemd user unit (for example `systemd-run --user --scope --collect --unit="capped-max-$$" -p MemoryMax=... -p MemorySwapMax=0 -- ...`, or `capped.sh` when its unattended mode is active). Nightwatch watches `capped-*.scope` units and soft-pauses (`SIGSTOP` / `SIGCONT`) them on heat instead of hard-killing random processes.
3. **Use Google Colab GPUs when faster.** For GPU-bound work (ML inference or training, batch Whisper transcription, embeddings, image/video models, or parallel sweeps), get `L4` or `G4` runtimes through [`colab-gate`](../colab-gateway/SKILL.md), never `colab new` directly. Queue one ticket per independent shard; the gateway grants as many as the account allows. Never wake `boxes.dev`, and do not use Agent 37 without Elhaam's explicit approval for that specific run.
4. **Never cut quality for speed.** Get speed from full hardware utilization, parallelism, and GPUs. Take the time needed for thorough research, full test runs, and careful verification.
5. **Re-check between stages.** On multi-stage or long-running work, re-run `detect_away.py --short` between stages. If Elhaam returns to the desk and unlocks the laptop, drop back to `laptop-compute-caps` right away.

## Hard guardrails

These limits apply even in max-compute mode:

- **Thermals:** Respect Nightwatch's soft ceilings of CPU `< 88 C`, NVMe composite `< 63 C`, and NVMe controller `< 85 C` (Nightwatch hard-kills on sustained `96 C` CPU / `68 C` NVMe). Step down workers or pause to cool if sensors hit the soft ceiling.
- **Disk:** Keep at least `10 GiB` free on `/`.
- **Battery:** Do not run max-compute on battery at or below `20%` charge.
- **Accessibility:** Never enable, start, or modify Orca, screen readers, speech-dispatcher, or desktop accessibility settings.

## What the detector checks

`scripts/detect_away.py` is stdlib-only and strictly read-only. It combines five host signals:

- **Screen lock:** GNOME `org.gnome.ScreenSaver.GetActive` and `loginctl` `LockedHint` on the local graphical session.
- **Display power:** GNOME `Mutter.DisplayConfig` `PowerSaveMode`, connected DRM output `dpms` files, and backlight `actual_brightness` / `bl_power` (an external monitor with `dpms=On` overrides a closed laptop lid).
- **Local input idle:** `org.gnome.Mutter.IdleMonitor.GetIdletime`. Unlocked idle ramps progressively: `< 15 min` (`< 900 s`) stays at `60%` (`capped_60`), `15–20 min` ramps to `70%` (`ramp_70`), `20–25 min` ramps to `85%` (`ramp_85`), and `>= 25 min` (`1500 s+`) unlocks `100%` (`max_100`).
- **Local mic and dictation:** `pactl` active capture streams / running non-monitor sources and the `mtime` of `~/.local/share/desktop-dictation/history.json` (never reads transcript text). Active mic capture or dictation within `90 s` while unlocked keeps the machine in `capped_60` (`at_desk`) mode regardless of idle time.
- **Nightwatch awake state:** `${XDG_RUNTIME_DIR}/nightwatch-awake` with a live PID check (reported in telemetry; unlocked idle still follows the progressive curve unless screen is locked).

If every presence probe fails (for example inside a headless container without a session bus), the detector fails safe to `capped`.
