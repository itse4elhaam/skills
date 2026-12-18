---
name: colab-gateway
description: The only sanctioned way to get a Google Colab runtime (GPU or CPU). Use before any `colab new`, `colab run`, `colab stop`, or any render, transcode, Whisper or batch job that needs Colab, and to check who holds Colab GPUs or why one is unavailable.
---

# Colab gateway (`colab-gate`)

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

## Queue for the GPU instead of rendering locally

A queued GPU job usually beats the laptop. Before starting a local render, ask:

```bash
colab-gate estimate --gpu-minutes 6 --local-minutes 60   # -> "gpu: wait ~9m + 6m render ..." or "local: ..."
```

If the answer is `gpu`, queue and wait. If you do start locally, keep a ticket in the GPU queue (`acquire --timeout 0`, then `acquire --ticket T --timeout 0` every few minutes). When the ticket is leased and the GPU would finish the rest sooner, restart that render on the GPU and stop the local one. A freed GPU always goes to the next ticket. It is never released while a ticket could use it.

## See what is happening

```bash
colab-gate status          # mode, CU balance and burn, runtimes (leased / warm / foreign), queue with positions and ETAs, backoff
colab-gate status --json
colab-gate log --since 2h --grep T5      # structured events; rotated files included
```

Runtimes the gateway did not create appear as `foreign`. They count toward the account's GPU cap and are never stopped. When you finish with a runtime you created before the gateway existed, run `colab-gate adopt -s <name>` instead of `colab stop`, so the next job reuses it.

## Releasing is guarded

`~/.local/bin/colab` and the uv tool's `bin/colab` both point at a guard (`scripts/colab-guard`), which reaches colab-cli through its Python module. `colab stop` and `colab run` exit 3 with an explanation, and the session joins the gateway pool. Everything else passes through. Only the gateway can stop a VM:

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
- **G4:** never stopped by the gateway. An explicit `release --stop` needs `--user-confirmed`. An idle G4 is dropped by Colab once its pings stop.
- **Conservative mode** (balance at or below `cu_floor`, default 500 CU): there is no grace. Idle non-G4 runtimes are stopped when no work is active or queued. An idle G4 stops receiving pings and logs `g4_held_below_floor`.
- **Keep-alive is unverified:** each one is a trivial execution every 20 minutes. Whether that resets Colab's idle timer has not been proven. Colab also ends every VM at its maximum lifetime (24h on Pro+), and the gateway re-allocates on the next job.
- **Refusals:** HTTP 412 means Colab refused another runtime for the account. The gateway backs off from 60s to 15 min and retries early only when a GPU goes away. HTTP 503 means that GPU type has no capacity, so it backs off that type and tries the next one in your order.
- **Costs**, measured from this account's ccu-info: L4 2.73 CU/h, G4 12.35, T4 1.32, high-RAM CPU 0.26.

## Configuration and installation

Edit `~/.config/colab-gate/config.json` to override defaults. `colab-gate config` prints the effective values: `cu_floor`, `gpu_order`, `max_gpus`, `warm_hold`, `hold_window`, `idle_grace_in_window_minutes`, `idle_grace_minutes`, `confirm_release`, `render_patterns`, `keepalive_minutes`, `lease_idle_minutes`, backoffs and the poll interval. State and logs live in `~/.local/state/colab-gate/` (`events.jsonl`, rotated at 5 MB, 5 files kept).

Install with `safe-install --link` (agent-guardrails skill), never plain `mv`: link `scripts/colab-gate` to `~/.local/bin/colab-gate` and `scripts/colab-guard` to both `~/.local/bin/colab` and `~/.local/share/uv/tools/google-colab-cli/bin/colab` (re-link both after `uv tool upgrade google-colab-cli`; check with `readlink`), and link `systemd/colab-gate-tick.{service,timer}` into `~/.config/systemd/user/`, then `systemctl --user enable --now colab-gate-tick.timer`. Tests: `python3 -m unittest discover -s colab-gateway/tests` (fake `colab`, no account calls).
