---
name: machine-truth
description: Ground truth for whether renders, heavy processes and capped-* jobs are running, frozen or idle, how much CPU they really use, and which Colab lease and GPU they hold. Use before reporting or acting on the state of any render, job, process or capped scope, in audits and status reports.
---

# machine-truth

Run `machine-truth` (or `machine-truth --json`) before you say a render or job is running, busy, stuck, frozen, or on a GPU. Cite its output, ideally as `evidence -- machine-truth` (agent-guardrails skill).

It lists every `capped-*` scope, every render process (patterns from `agent-guardrails/rules.json`) and any process using at least 25% of a core over the last minute. For each one:

- **state**:
  - `FROZEN`: the cgroup freezer is set (`cgroup.events: frozen 1`).
  - `STOPPED`: SIGSTOP.
  - `IDLE`: under 1% CPU over the last minute.
  - `RUNNING`.
  - `UNKNOWN`: no CPU history yet, and `--live-seconds 0` was given.
- **cpu 1m / 5m**: the share of one core actually used, from kernel counters.
- **slice**: the cgroup slice and scope.
- **lease**: the Colab lease, labelled with the granted accelerator (for example `ep1-shorts@L4`) from colab-gate's state.

## Don't infer liveness from ps or age

- A frozen process still shows `S` in `ps`.
- Wall-clock age (`etime`, "36 minutes in") keeps growing while nothing happens.
- A job name that says `g4` is what was requested, not what was granted.

Report the `state` and `cpu` columns, not these.

## Install

Link `scripts/machine-truth` to `~/.local/bin/machine-truth` with `safe-install --link`. Link `systemd/machine-truth-sample.{service,timer}` into `~/.config/systemd/user/`, then run `systemctl --user enable --now machine-truth-sample.timer`. The timer records a sample every 30 s, so 1- and 5-minute figures exist. Without history, the tool measures live for 3 s and says so. It is read-only. Tests (`python3 -m unittest discover -s machine-truth/tests`) use a fake cgroup tree and `/proc`.
