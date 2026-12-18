---
name: colab-gateway
description: The only sanctioned way to get a Google Colab runtime (GPU or CPU). Use before any `colab new`, `colab run`, `colab stop`, or any render, transcode, Whisper or batch job that needs Colab, and to check who holds Colab GPUs or why one is unavailable.
---

# Colab gateway (`colab-gate`)

Every agent on this machine gets Colab runtimes through `colab-gate`. It keeps one FIFO queue per class (GPU, CPU), sends at most one allocation request at a time, backs off on refusals, and keeps freed runtimes warm for the next job. Never call `colab new`, `colab run` or `colab stop` yourself, and never loop on `colab new`. Use plain `colab exec / upload / download / ssh -s <session>` on the session the gateway gives you.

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

- `acquire` blocks up to `--timeout` seconds (default 540, under agent tool limits) and then exits 75 with the ticket. Call again with `--ticket` within 15 minutes or the ticket expires. `--timeout -1` waits forever (scripts).
- A lease that shows no use for 45 minutes returns to the pool. Use is a recent `colab exec` on the session, or a local process with `-s <session>` on its command line. For long silent work, run `colab-gate renew --lease L8`.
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

## Behaviour

- **Aggressive mode** (balance above `cu_floor`, default 500 CU): released runtimes stay warm and go to the next queued job. A timer sends a trivial execution every 20 minutes so Colab's idle reaper does not take them. Colab ends every VM at its maximum lifetime (24h on Pro+). The gateway notices the loss and the next job allocates again.
- **Conservative mode** (balance at or below `cu_floor`): runtimes stop on release unless a queued job wants them, and no warm runtimes are held.
- **Refusals:** HTTP 412 means Colab refused another runtime for the account. The gateway backs off from 60s to 15 min and retries early only when a GPU goes away. HTTP 503 means that GPU type has no capacity, so it backs off that type and tries the next one in your order.
- **Costs**, measured from this account's ccu-info: L4 2.73 CU/h, G4 12.35, T4 1.32, high-RAM CPU 0.26.

## Configuration and installation

Edit `~/.config/colab-gate/config.json` to override defaults. `colab-gate config` prints the effective values: `cu_floor`, `gpu_order`, `max_gpus`, `warm_hold`, `warm_max_idle_hours`, `keepalive_minutes`, `lease_idle_minutes`, backoffs and the poll interval. State and logs live in `~/.local/state/colab-gate/` (`events.jsonl`, rotated at 5 MB, 5 files kept).

Install: link `scripts/colab-gate` to `~/.local/bin/colab-gate`, and link `systemd/colab-gate-tick.{service,timer}` into `~/.config/systemd/user/`, then `systemctl --user enable --now colab-gate-tick.timer`. Tests: `python3 -m unittest discover -s colab-gateway/tests` (fake `colab`, no account calls).
