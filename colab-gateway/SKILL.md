---
name: colab-gateway
description: The only sanctioned way to get a Google Colab runtime (GPU or CPU). Use before any `colab new`, `colab run`, `colab stop`, or any render, transcode, Whisper or batch job that needs Colab, to run tests, typecheck, lint or builds off a busy laptop (`colab-overflow`), and to check who holds Colab GPUs or why one is unavailable.
---

# Colab gateway (`colab-gate`)

**Live state comes from `machine-truth`.** Before reporting or acting on whether a render, heavy job or `capped-*` scope is running, frozen, idle or on which GPU, run `evidence -- machine-truth` and cite it. ps state, process age and job names don't show liveness.

Every agent on this machine gets Colab runtimes through `colab-gate`. GPUs stay held while editing work goes on: **never release one to save credits, and never release a G4 unless Elhaam explicitly says so in the conversation.** It keeps one FIFO queue per class (GPU, CPU), sends at most one allocation request at a time, backs off on refusals, and keeps freed runtimes warm for the next job. Never call `colab new`, `colab run` or `colab stop` yourself, and never loop on `colab new`. Use plain `colab exec / upload / download / ssh -s <session>` on the session the gateway gives you.

## Get a runtime

Wrap the whole job when it runs as one command. The gateway queues, sets `$COLAB_SESSION`, runs the command, and returns the runtime to the pool even if the command fails:

```bash
colab-gate run --job ep1-short01-render --gpu-order G4,L4 -- ./render_on_colab.sh
```

For step-by-step agent work, acquire then release:

```bash
colab-gate acquire --job ep1-short01-render --gpu-order G4,L4 --json
# exit 0  -> {"status":"leased","session":"gate-g4-7","lease":"L8","accel":"G4",...}
# exit 75 -> {"status":"queued","ticket":"T5","position":2,"eta_s":540,"why":"..."}
colab-gate acquire --ticket T5 --job ep1-short01-render --json   # keep waiting, same place in line
colab exec -s gate-g4-7 --timeout 0 -f job.py                    # use the session normally
colab-gate release --lease L8                                     # never `colab stop`
```

`release` returns the runtime to the pool. It never stops the VM.

Each lease belongs to the thread or job that acquired it: `--owner`, else `$COLAB_GATE_OWNER`, `$T3CODE_THREAD_ID` (set in every T3 Code agent shell), `$CODEX_THREAD_ID` or `$CLAUDE_CODE_SESSION_ID`. `status` shows the owner. Release and stop are refused with exit 3 for a lease you don't own, unless Elhaam explicitly tells you to take it (`--user-confirmed`). `release --all` is always refused. Leases from before ownership existed have no owner and can still be returned.

- `acquire` blocks up to `--timeout` seconds (default 540, under agent tool limits) and then exits 75 with the ticket. Call again with `--ticket` within 15 minutes or the ticket expires. `--timeout -1` waits forever (scripts).
- A lease that shows no use for 45 minutes returns to the pool. It stays warm and is not stopped. Use is a recent `colab exec` on the session, or a local process with `-s <session>` on its command line. For long silent work, run `colab-gate renew --lease L8`.
- Work in a job directory such as `/content/jobs/<lease>`. A warm runtime still has the previous job's files.
- `--cpu` asks for a high-RAM CPU runtime. CPU requests have their own queue and are almost always granted.

## Render only on Colab

Elhaam's rule since Dec 19: every render runs on Colab through this gateway, with no local renders, not even short ones. `colab-gate status` shows `local renders: OFF` while the rule holds. Only Elhaam lifts it, with `colab-gate policy local-render=on`. `colab-gate policy local-render=off` sets it again.

- `colab-gate local-ok --command "<cmd>"` exits 3 for a local render (`REELX_FRAMES=local`, `--local` on a render script, `remotion render`, ffmpeg with a video encoder, `blender -b`) and 0 for anything else. `vstore.py render` is allowed because it also drives Colab renders. The pre-exec hooks (`agent-guardrails`) and `capped.sh` ask it, and so does the content pipeline's local fallback (`colab_batch.local_render_allowed`).
- On exit 3, do not work around it. Queue for a runtime (`colab-gate run --job <name> [--cpu | --gpu-order G4,L4] -- <cmd>`) and wait your turn. Remotion on Colab renders on the CPU, so `--cpu` runtimes work when no GPU is free.
- With local rendering allowed, `colab-gate estimate --gpu-minutes 6 --local-minutes 60` says whether queueing beats the laptop.

Enforcement doesn't depend on any agent following this page:
- `colab-gate policy` keeps the flag file `~/.local/state/colab-gate/local-render-off` in step with the switch.
- `scripts/shims/render-shim` is installed as `~/.local/bin/ffmpeg` and `~/.local/bin/node`, ahead of the real binaries on PATH. In an agent process (`CLAUDECODE`, `T3CODE_THREAD_ID`, `CODEX_*`, `OPENCODE`), while the flag exists, it refuses a video encode or a Remotion `render` with exit 3. This holds even when old code in a stale worktree spawns them itself.
- `remotion bundle` runs in `background.slice` at 2 CPUs. Probes, audio work, stream copies and stills pass through untouched, and so does everything in Elhaam's own shells.
- The content repo's `build_guard` applies the same check to every subprocess a render script starts.

## Run tests, builds and checks on Colab (`colab-overflow`)

When the laptop is busy, any thread may run a test suite, typecheck, lint or build on the CPU runtime the gateway holds for overflow work. It is optional, and the checks you owe stay the same.

```bash
colab-overflow status                                                       # free slots
colab-overflow run -- 'pnpm build && pnpm exec vitest run <files>'           # this worktree as it is now, uncommitted edits included
colab-overflow run --commit <sha> -- 'pnpm build && pnpm exec vitest run'   # a commit, from any checkout of the repo
colab-overflow run --browser -- 'pnpm build && pnpm test:e2e'                 # Playwright, headless Chromium
colab-overflow run --whole -- pnpm test                                     # both slots: full suites and timings
```

Each job gets a fresh copy of the code, a clean dependency install, the Node version on your PATH (`--node` overrides), and its own Postgres 16 and Redis 7.4 through `DATABASE_URL` and `REDIS_URL`. Your worktree is only read, so files a job writes (`dist`, snapshots, reports) do not come back, and nothing is built yet when your command starts: put the build in the command. The log path is printed.

- **Exit code:** it is the command's own. Don't pipe `colab-overflow` into `tail` or `grep`, which hides it; read the log. **75 with `NO RESULT` means Colab gave no answer**: neither a pass nor a fail. Run the command locally.
- **When to switch:** never move work that is running. Switch between laptop and Colab only at a clean point, such as after a commit or between two checks. If you have to leave Colab, let the job finish or rerun it locally from the start. Never combine half a run from each.
- **Quality:** run the same checks at the same depth. A failure on Colab is a failure; look into it, don't skip it. The pre-push hook still runs locally.
- **Differences:** Colab has FFmpeg 6.1 and the laptop 4.4. A clip-check bug that only shows on 4.4 passed on Colab, so run tests that call FFmpeg on the laptop too. Stopwatch tests can fail when both slots are busy; rerun that file alone, don't skip it. Colab has far fewer fonts, so check a layout or text-fit failure on the laptop before you change code for it.
- **Comparisons:** take both sides of a before/after timing on the same machine.
- **Keep local:** work that needs his browser, a paid key, a secret, or files outside the repo. `.env*` and key files are never uploaded; don't pass secrets with `--env`.
- **Browser tests:** `--browser` installs the Chromium that the project's Playwright version asks for; `playwright test` or `test:e2e` in the command turns it on, so leave out `playwright install --with-deps`. Anything else that starts the suite needs the flag. One browser run goes at a time, because the suites use fixed ports; the next one queues without holding a slot. Traces and screenshots stay on Colab and are deleted with the job, so rerun a failing spec on the laptop to look at it.
- **Slots:** there are two per runtime, 4 CPUs each. `--wait` (default 120 s) sets how long to queue before exit 75.
- **Leases:** the tool uses leases whose job name starts with `overflow`. It never requests, releases or stops a runtime, and neither should you. To add capacity: `colab-gate acquire --cpu --job overflow-cpu-N`, then `colab-overflow up`.
- **Trouble:** `~/.local/state/colab-overflow/events.jsonl` records every run and every no-answer with its reason. The shared SSH connection is the user unit `colab-overflow-<session>`; the next call reopens it if it drops.

## Queue order

The queue is FIFO per class. Move a ticket only on Elhaam's or the manager's say-so:

```bash
colab-gate prioritize --ticket T31 --reason "Elhaam: full Ep1 on a G4 now" [--until-ready]
colab-gate ready --ticket T31          # with --until-ready the ticket keeps first place but is skipped until this
```

A ticket that is not ready, or whose GPU types are all out of capacity, does not hold back later tickets that accept a different type. For example, an L4 still goes to the next job while a G4-only ticket waits.

Pin a job Elhaam says must not lose its runtime:

```bash
colab-gate pin --ticket T31 --reason "Elhaam: do not let go"   # or --lease L40
```

The lease is never released, reclaimed for idling, swapped or handed off, and its runtime keeps getting keep-alives, until its owner runs `colab-gate release --lease <L> --delivered`. `--user-confirmed` does not override a pin.

## See what is happening

```bash
colab-gate status          # mode, CU balance and burn, runtimes (leased / warm / foreign), queue with positions and ETAs, backoff
colab-gate status --json
colab-gate log --since 2h --grep T5      # structured events; rotated files included
```

Runtimes the gateway did not create appear as `foreign`. They count toward the account's GPU cap and are never stopped. When you finish with a runtime you created before the gateway existed, run `colab-gate adopt -s <name>` instead of `colab stop`, so the next job reuses it.

## Releasing is guarded

`~/.local/bin/colab` and the uv tool's `bin/colab` both point at a guard (`scripts/colab-guard`), which reaches colab-cli through its Python module. `colab stop` and `colab run` exit 3 with an explanation, and the session joins the gateway pool. A legacy `colab new -s NAME --gpu X` (old scripts, stale worktrees) joins the queue under that name. It exits 1 with "412 queued" until its turn comes, and each retry keeps its place. Everything else passes through. Only the gateway can stop a VM:

```bash
colab-gate release -s <session> --stop                     # refused (exit 3) while any job is queued or holds a lease,
                                                           # render work runs on this machine, inside the hold window, or for any G4
colab-gate release -s <session> --stop --user-confirmed    # only after Elhaam explicitly says to release it
```

On exit 3, do not retry or work around it. Relay the refusal text to Elhaam: it says why the release was refused, the CU/h it would save, how long getting that GPU back has taken, and which jobs would wait or fall back to CPU. Ask him, and add `--user-confirmed` only on his explicit yes.

## Behaviour

- **Speed first, without holding blindly:**
  - With no GPU held, the gateway hunts: one request at a time, short backoffs, trying each type in order.
  - While GPUs are held, renders queue onto them.
  - While any job is queued or running, a runtime is never let go.
  - When more than one job is waiting, it tries for another GPU while holding the first.
- **Idle runtimes:** when nothing is queued or running and no render runs locally, a runtime keeps its keep-alive for a grace period: `idle_grace_in_window_minutes` (60) inside the hold window (`hold_window`, default 12:00–05:00 PKT), `idle_grace_minutes` (20) outside it. Then the pings stop (`keepalive_stopped` event) and Colab's own idle disconnect, about 90 minutes and unpublished, drops the VM. The gateway never explicitly stops a runtime on idle.
- **Auto-swap** (manager ruling, Dec 19): Colab allows only so many live GPUs per account. An idle L4 or T4 is stopped (`gpu_swap` event) when all of these hold:
  - no queued or leased job accepts it;
  - nothing has used it for `swap_min_idle_minutes` (3);
  - a ready ticket wants a type that isn't live, and Colab is refusing with 412 at the current GPU count.
  It is never a G4 or a leased runtime. For `swap_regrab_minutes` (20) after a swap, the gateway requests only the wanted type. After that it asks for an L4 again if any queued job accepts one.
- **Manager notices:** GPU swaps and the CU floor add one JSON line each to `~/.local/state/colab-gate/manager-notices.jsonl`. The manager reads that file.
- **G4:** never stopped by the gateway. An explicit `release --stop` needs `--user-confirmed`. An idle G4 is dropped by Colab once its pings stop.
- **Conservative mode** (balance at or below `cu_floor`, default 500 CU): there is no grace. Idle non-G4 runtimes are stopped when no work is active or queued. An idle G4 stops receiving pings and logs `g4_held_below_floor`.
- **Keep-alive is unverified:** each one is a trivial execution every 20 minutes. Whether that resets Colab's idle timer has not been proven. Colab also ends every VM at its maximum lifetime (24h on Pro+), and the gateway re-allocates on the next job.
- **Gather GPUs** (Elhaam, Dec 19): while any ticket is queued, the gateway keeps asking for one more GPU. The systemd tick does this even when no caller is polling. It holds everything it gets under the hold policy, sends one request at a time, and stops gathering beyond the first GPU at or below `cu_floor`.
- **Refusals:** HTTP 412 means Colab refused another runtime for the account. The gateway probes again after 5–10 minutes (`backoff_412_s`, ±20% jitter), or sooner when a GPU goes away. HTTP 503 means that GPU type has no capacity, so it backs off that type and tries the next one in your order.
- **Learned cap:** each grant and each 412 updates `cap` in `status`. The log records `cap_learned` (a new high of GPUs held at once) and `cap_refused_at` (the GPU count when Colab refused).
- **CU floor signal:** at or below `cu_floor` the gateway writes `~/.local/state/colab-gate/cu-floor-reached.json` and logs `cu_floor_reached`. `status` shows it. The file goes away when the balance recovers. Elhaam has not chosen a policy below the floor; the manager checks the file and asks him.
- **Editor machine:** it shares this Google account. Its threads dispatch through this laptop's queue (hub-first). A thread handed off to this laptop already uses this gateway. Work that runs on the editor machine itself must queue here too, by running `colab-gate` on this laptop over SSH (Tailscale). It must never call `colab new` there.
- **Costs**, measured from this account's ccu-info: L4 2.73 CU/h, G4 12.35, T4 1.32, high-RAM CPU 0.26.

## Configuration and installation

Edit `~/.config/colab-gate/config.json` to override defaults. `colab-gate config` prints the effective values: `cu_floor`, `gpu_order`, `max_gpus`, `warm_hold`, `hold_window`, `idle_grace_in_window_minutes`, `idle_grace_minutes`, `confirm_release`, `render_patterns`, `keepalive_minutes`, `lease_idle_minutes`, backoffs and the poll interval. State and logs live in `~/.local/state/colab-gate/` (`events.jsonl`, rotated at 5 MB, 5 files kept).

Install with `safe-install --link` (agent-guardrails skill), never plain `mv`: link `scripts/colab-gate` to `~/.local/bin/colab-gate` and `scripts/colab-guard` to both `~/.local/bin/colab` and `~/.local/share/uv/tools/google-colab-cli/bin/colab` (re-link both after `uv tool upgrade google-colab-cli`; check with `readlink`), and link `systemd/colab-gate-tick.{service,timer}` into `~/.config/systemd/user/`, then `systemctl --user enable --now colab-gate-tick.timer`. Link `scripts/colab-overflow` to `~/.local/bin/colab-overflow` the same way. Tests: `python3 -m unittest discover -s colab-gateway/tests` (fake `colab`, no account calls).
