---
name: laptop-compute-caps
description: Laptop compute caps - keep Elhaam's workstation at or under 50% CPU and 70% RAM. Use before running anything CPU- or RAM-heavy on this machine (model runs, transcription, ffmpeg encodes, renders, big builds or test suites), or when deciding whether to request remote compute.
---

# Laptop compute caps

Before throttling a heavy job, check whether Elhaam is away from the desk:

```bash
python3 ~/.agents/skills/away-mode-max-compute/scripts/detect_away.py --short
```

If it prints `tier=max_100` (`recommended=max_compute`), `tier=ramp_85`, or `tier=ramp_70`, follow the progressive curve below (or `away-mode-max-compute` at `max_100`). Stay at `50%` CPU / `70%` RAM whenever he is at the desk (`tier=capped_50`, `recommended=capped`) or a guardrail blocks ramp-up (`tier=throttled_away`).

Light tasks such as ffprobe, stream copies, git and small scripts can run directly. Run heavy local jobs through [the capped launcher](scripts/capped.sh).

Remote compute is off by default. Only use Agent 37 with Elhaam's explicit permission for the specific run, including jobs on an already-running instance. A setup request or approval for a previous run does not grant permission for the next. Never launch or wake boxes.dev.

## The caps (progressive away-mode curve)

The **whole machine** stays within the active tier's budget while agent work runs: the job plus everything already running (other agents' jobs, his browser and apps). Budget against the machine's current load, never the job alone. One capped heavy job at a time.

- **Active, mic/dictation active (within 90 s), or unlocked idle `< 15 min` (`< 900 s`):** `50%` CPU (`<= floor(nproc * 0.50)`), `70%` RAM (`capped_50`).
- **Unlocked idle `15–20 min` (`900–1200 s`):** `70%` CPU (`floor(nproc * 0.70)`), `75%` RAM (`ramp_70`).
- **Unlocked idle `20–25 min` (`1200–1500 s`):** `85%` CPU (`floor(nproc * 0.85)`), `80%` RAM (`ramp_85`).
- **Screen locked (immediately) or unlocked idle `>= 25 min` (`1500 s+`):** `100%` CPU (all CPUs), `85%` RAM (`max_100`), still thermally governed (`CPU < 85 C` soft step-down / `88 C` ceiling, `NVMe < 62 C` / `63 C` ceiling), disk `>= 35 GiB` hard floor, battery `> 20%`.
- **Hard 35 GiB NVMe free-space floor (all tiers):** `/` must stay at or above **35 GiB** free (override with `--min-free-gb N`, default `35`) to prevent NVMe SSD write amplification and desktop I/O stalls. Below 35 GiB, `capped.sh` sends a critical desktop notification (`notify-send -u critical`) and refuses to start — or stops a running capped job mid-run on its 2 s governor check.
- **Instant snap-back on return:** the governor polls every **2 s** and immediately snaps all PIDs/threads in `cgroup.procs` back down to `<= 50%` CPU on unlock/input (`GetIdletime < 5000 ms`) or mic/dictation activity, without killing the job.

## Run a job capped

```bash
~/.agents/skills/laptop-compute-caps/scripts/capped.sh [--cpus N] [--mem SIZE] [--lock NAME] [--min-free-gb N] [--io-write-max SIZE|off] [--io-weight N] -- <cmd...>
```

In order, it:

1. Checks free space on `/` against the hard floor (`--min-free-gb`, default `35` GiB). Below the floor, it fires a critical desktop notification and exits before starting the job.
2. Queues on `~/.cache/capped/<NAME>.lock` (default `heavy`, shared by every agent), so one capped job runs at a time.
3. Waits while machine RAM use (total minus available) is above the tier's start gate (`60%` at `capped_50`, up to `75%` at `max_100`).
4. Samples `/proc/stat` for 1.5 s and sets the caps for the active tier (`50%` / `70%` / `85%` / `100%` of `nproc` minus busy CPUs, at least 1; RAM cap minus used). `--cpus` and `--mem` (IEC: `512M`, `12G`) act only as upper bounds.
5. Runs the command in a systemd user scope (`capped-<NAME>-<pid>.scope`) with `MemoryMax`, `MemorySwapMax=0`, and cgroup v2 I/O limits (`IOWeight=10` and `IOWriteBandwidthMax=<root-disk> 150M`, probed with safe fallback if unsupported), pinned with `taskset` to the least-busy CPUs, under `nice -n 19` and `ionice -c3`.
6. Governs CPUs, thermals, and disk space while the command runs. Every **2 s** it checks `/` free space (sending `notify-send -u critical` and terminating the scope if `/` drops below `--min-free-gb`), whole-machine CPU, the active progressive tier (`50% -> 70% -> 85% -> 100%`), and CPU/NVMe temperatures. The moment Elhaam returns (unlock with input, `GetIdletime < 5000 ms`, or mic/dictation active), it immediately snaps the job back down to `<= 50%` CPU. Above the tier's target or thermal limit (`CPU >= 85 C` or `NVMe >= 62 C`), it shrinks the job; below the low band and cool (`CPU < 80 C` and `NVMe < 58 C`), it grows the job by 1 CPU up to the active tier's ceiling (capped by `--cpus` if given). It re-pins with `taskset -acp` only the processes listed in the job scope's `cgroup.procs`, so it covers the job's children and every thread and never touches another process. Each change is logged with a timestamp. The governor exits with the command.

It prints the machine load, the chosen caps and each governor change to stderr and exits with the command's code. Exit 137 means the job was killed at the memory cap. The queue and the RAM wait can block for minutes, so run long jobs in the background and poll their log.

**Match the program's threads to the pinned CPUs.** The command sees `CAPPED_CPUS`, `CAPPED_MEM` (bytes), `OMP_NUM_THREADS`, `MKL_NUM_THREADS` and `OPENBLAS_NUM_THREADS`. Pass `CAPPED_CPUS` to the program's own flag inside `bash -c`, so it expands after the caps are chosen:

```bash
capped.sh -- bash -c 'ffmpeg -threads "$CAPPED_CPUS" -i in.mov ... out.mp4'
capped.sh --mem 12G -- bash -c 'python -I transcribe.py --threads "$CAPPED_CPUS" ...'   # faster-whisper cpu_threads
```

## Why these mechanisms

Proven on this machine, 15 Nov 2026: i7-1370P, 20 logical CPUs (6 P-cores with HT are CPUs 0-11, 8 E-cores are 12-19), 62 GiB RAM, 19 GiB swap, cgroup v2.

- The user systemd instance delegates only the `memory` and `pids` controllers (`cat /sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/cgroup.controllers`). `systemd-run --user -p CPUQuota=` therefore has no effect. CPU is capped by pinning (`taskset`) and priority (`nice`), RAM by the scope's `MemoryMax`.
- `MemorySwapMax=0` makes a job die at its cap instead of pushing the laptop into swap.
- `ionice -c3` acts only under the BFQ I/O scheduler and is silently ignored on `nvme0n1` (`kyber`). `capped.sh` therefore resolves the root physical disk (`/dev/nvme0n1` under LVM/LUKS) and passes cgroup v2 `IOWeight=10` and `IOWriteBandwidthMax=/dev/nvme0n1 150M` to `systemd-run` (with safe fallback if unsupported). Kernel enforcement of `io.*` inside user scopes requires `Delegate=pids memory io` on `user@.service` (`/etc/systemd/system/user@.service.d/delegate.conf`); `capped.sh` logs whether the `io` controller is currently delegated.
- The **35 GiB** free-space floor on `/` protects the NVMe SSD from write amplification and sudden latency spikes when free SLC cache shrinks. Both the pre-flight gate and the 2 s governor enforce it and fire `notify-send -u critical` on breach.
- A cap set once at start doesn't hold: in a test on 15 Nov 2026, other load rose mid-run and the machine reached 57.7%, hence the governor. The memory cap stays fixed at its start value.
- The governor can only shrink the job. When other load alone is above 50%, the machine stays above 50% even with the job at 1 CPU.

## Check a running job

Sample the whole machine, not the job:

```bash
a=$(head -1 /proc/stat); sleep 1; b=$(head -1 /proc/stat)
paste -d' ' <(echo "$a") <(echo "$b") | awk '{h=NF/2; for(i=2;i<=9;i++) t+=$(i+h)-$i; d=$(5+h)+$(6+h)-$5-$6; printf "machine CPU %.0f%%\n", 100*(t-d)/t}'
top -bn2 -d1 | grep '%Cpu' | tail -1    # the second frame is a clean 1 s sample
free -g                                  # (total - available) / total stays at or under 0.70
```

If the machine stays above 50% with the job governed down to 1 CPU, or RAM goes above 70%, stop the job and rerun it later through `capped.sh`.
