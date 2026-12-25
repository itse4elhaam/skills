---
name: laptop-compute-caps
description: Laptop compute caps - keep Elhaam's workstation at or under 60% CPU and 85% RAM, and cap disk writes. Use before running anything CPU-, RAM- or disk-heavy on this machine (model runs, transcription, ffmpeg encodes, renders, big builds or test suites, backup timers), when the laptop lags, or when deciding whether to request remote compute.
---

# Laptop compute caps

**Live state comes from `machine-truth`.** Before reporting or acting on whether a render, heavy job or `capped-*` scope is running, frozen, idle or on which GPU, run `evidence -- machine-truth` and cite it. ps state, process age and job names don't show liveness.

Before throttling a heavy job, check whether Elhaam is away from the desk:

```bash
python3 ~/.agents/skills/away-mode-max-compute/scripts/detect_away.py --short
```

If it prints `tier=max_100` (`recommended=max_compute`), `tier=ramp_85`, or `tier=ramp_70`, follow the progressive curve below (or `away-mode-max-compute` at `max_100`). Stay at `60%` CPU / `85%` RAM whenever he is at the desk (`tier=capped_60`, `recommended=capped`). Stay at `50%` CPU / `85%` RAM when a guardrail blocks ramp-up while he is away (`tier=throttled_away`). RAM is `85%` (about 53 GiB) in every tier; only CPU ramps.

Light tasks such as ffprobe, stream copies, git and small scripts can run directly. Run heavy local jobs through [the capped launcher](scripts/capped.sh). Put package caches, build caches and test databases in [the RAM build cache](#ram-build-cache).

Remote compute is off by default. Only use Agent 37 with Elhaam's explicit permission for the specific run, including jobs on an already-running instance. A setup request or approval for a previous run does not grant permission for the next. Never launch or wake boxes.dev.

## When the laptop lags

Find out who is writing to disk first. Disk writes are the usual cause when CPU and RAM look fine:

```bash
~/.agents/skills/laptop-compute-caps/scripts/disk-writes.py report 10   # who wrote in the last 10 min
~/.agents/skills/laptop-compute-caps/scripts/disk-writes.py live 10     # sample the next 10 s
cat /proc/pressure/io                                                    # some avg10 above ~20 means lag
```

`disk-writes.service` (a user service) samples every cgroup's `io.stat` once a minute and appends the busy minutes to `~/.local/state/disk-writes/writes.jsonl`. The log rotates at 1 MiB, which covers about a week. It counts bytes on the `/` device only, since the NVMe and LUKS layers repeat the same bytes. `user:app.slice/(exited)` means a job that ended between samples. `(kernel)` covers journal commits and other writes no cgroup accounts for. Then cap or move the writer: run it through `capped.sh`, give its unit `io-cap-self.sh` (below), or move its scratch to `/dev/shm`.

## Temperature history

`thermal-log.service` (a user service from `~/dotfiles/scripts/install-thermal-log`) logs CPU package, hottest core, NVMe, clocks, busy %, package throttle events, tier and capped scopes every 30 s to `~/.local/state/thermal-log/`. Check it before judging whether a job ran hot or a cooling change helped:

```bash
thermal-log now                          # live reading + logger health
thermal-log summary --since 24h          # avg / p95 / max, minutes over 85/88/91/96 C, throttle events
thermal-log peaks --since 7d --over 88   # hot episodes and the capped jobs running then
```

The power profile is system76-power **Balanced** (since 19 Dec 2026). It stays Balanced across AC replug and reboot, and system76-power is the only power manager. `~/dotfiles/apps/power-balanced/install` set this up. It disabled `ac-performance.service`, which forced Performance on AC, and renamed its udev rule to `.rules.disabled`. It also turned TLP off with `/etc/tlp.d/99-off-system76-power.conf` (`TLP_ENABLE=0`) and masked `tlp.service`. The touchpad's I2C controller stays out of runtime PM through `/etc/udev/rules.d/85-elan-i2c-no-autosuspend.rules`. To undo all of it, run `install --uninstall`.

Heat tracks package watts more than CPU count. The firmware caps sustained power (PL1) at 28 W and allows 60 W bursts (PL2), and at about 23% machine busy the package already sat at 28 W. A 19 Dec 2026 spot test on a Remotion render, 2 to 3 min per phase with an uncontrolled workload, gave these results: PL1 28 W averaged 80 C and peaked at 91 C; PL1 20 W averaged 70 C and peaked at 76 C. Throughput was not measured, and neither was a full-machine load.

## The caps (progressive away-mode curve)

The **whole machine** stays within the active tier's budget while agent work runs: the job plus everything already running (other agents' jobs, his browser and apps, the RAM folders under `/dev/shm`). Budget against the machine's current load, never the job alone. Two queues run side by side, one job each:

- **`heavy`** (the default): builds, encodes, transcription, test suites.
- **`mem`** (`--lock mem`): memory-heavy, CPU-light jobs such as dev servers, type-checkers and test databases. It defaults to `--cpus 2`, so it fits beside the heavy job inside the CPU cap.

The tiers:

- **Active, mic/dictation active (within 90 s), or unlocked idle `< 15 min` (`< 900 s`):** `60%` CPU (`<= floor(nproc * 0.60)`), `85%` RAM (`capped_60`).
  - **Raised for now (Elhaam, 2026-12-25: "stay until 14 for now"):** `capped.sh` uses `70%` (14 of 20 CPUs) in this tier and logs it as `capped_70`. Where this page says `60%` at the desk, use `70%`. To undo, set `DESK_TIER` in `capped.sh` back to `capped_60 60 85`.
- **Unlocked idle `15–20 min` (`900–1200 s`):** `70%` CPU (`floor(nproc * 0.70)`), `85%` RAM (`ramp_70`).
- **Unlocked idle `20–25 min` (`1200–1500 s`):** `85%` CPU (`floor(nproc * 0.85)`), `85%` RAM (`ramp_85`).
- **Screen locked (immediately) or unlocked idle `>= 25 min` (`1500 s+`):** `100%` CPU (all CPUs), `85%` RAM (`max_100`), still thermally governed (`CPU < 85 C` soft step-down / `88 C` ceiling, `NVMe < 62 C` / `63 C` ceiling), disk `>= 35 GiB` hard floor, battery `> 20%`.
- **When the floor trips, move output to Google Drive — nothing else.** Don't lower `--min-free-gb`, don't delete files, don't hunt for space. Rerun the job writing scratch to `/dev/shm/<job>` and outputs straight to Drive with `rclone copy`/`rclone copyto ... gdrive:<dest>` (the `~/GoogleDrive` mount is read-only; read inputs from it). Report the Drive path. Freeing disk space is the user's call.
- **Hard 35 GiB NVMe free-space floor (all tiers):** `/` must stay at or above **35 GiB** free (override with `--min-free-gb N`, default `35`) to prevent NVMe SSD write amplification and desktop I/O stalls. Below 35 GiB, `capped.sh` sends a critical desktop notification (`notify-send -u critical`) and refuses to start — or stops a running capped job mid-run on its 2 s governor check.
- **Instant snap-back on return:** the governor polls every **2 s** and immediately snaps all PIDs/threads in `cgroup.procs` back down to `<= 60%` CPU on unlock/input (`GetIdletime < 5000 ms`) or mic/dictation activity, without killing the job.

## Run a job capped

```bash
~/.agents/skills/laptop-compute-caps/scripts/capped.sh [--cpus N] [--mem SIZE] [--lock NAME] [--min-free-gb N] [--io-write-max SIZE|off] [--io-weight N] -- <cmd...>
```

In order, it:

1. Checks free space on `/` against the hard floor (`--min-free-gb`, default `35` GiB). Below the floor, it fires a critical desktop notification and exits before starting the job.
2. Queues on `~/.cache/capped/<NAME>.lock` (default `heavy`, shared by every agent), so one job runs per queue.
3. Waits while machine RAM use (total minus available) is above the `75%` start gate, or while other running capped jobs' unspent `MemoryMax` leaves less than 1 GiB under the cap.
4. Samples `/proc/stat` for 1.5 s and sets the caps for the active tier (`60%` / `70%` / `85%` / `100%` of `nproc` minus busy CPUs, at least 1). The RAM budget is the `85%` cap minus RAM in use, minus the unspent `MemoryMax` of other running capped jobs. A job outside the `mem` queue leaves min(12 GiB, a third) of that budget for the `mem` queue. `--cpus` and `--mem` (IEC: `512M`, `12G`) act only as upper bounds.
5. Runs the command in a systemd user scope (`capped-<NAME>-<pid>.scope`) with `MemoryMax` and `MemorySwapMax=0`, pinned with `taskset` to the least-busy CPUs, under `nice -n 19` and `ionice -c3`. It writes the scope's `io.max` directly to cap writes at **40 MB/s** (`--io-write-max`) on every layer under `/` (NVMe, LUKS `cryptroot`, LVM `data-root`), and points `TMPDIR` at `/dev/shm/capped-<NAME>-<pid>` (RAM, counted against the memory cap, removed on exit; `--tmp disk` opts out).
6. Governs CPUs, thermals, and disk space while the command runs. Every **2 s** it checks `/` free space (sending `notify-send -u critical` and terminating the scope if `/` drops below `--min-free-gb`), whole-machine CPU, the active progressive tier (`60% -> 70% -> 85% -> 100%`), and CPU/NVMe temperatures. The moment Elhaam returns (unlock with input, `GetIdletime < 5000 ms`, or mic/dictation active), it immediately snaps the job back down to `<= 60%` CPU. Above the tier's target or thermal limit (`CPU >= 85 C` or `NVMe >= 62 C`), it shrinks the job; below the low band and cool (`CPU < 80 C` and `NVMe < 58 C`), it grows the job by 1 CPU up to the active tier's ceiling (capped by `--cpus` if given). It re-pins with `taskset -acp` only the processes listed in the job scope's `cgroup.procs`, so it covers the job's children and every thread and never touches another process. Each change is logged with a timestamp. The governor exits with the command.

It prints the machine load, the chosen caps and each governor change to stderr and exits with the command's code. Exit 137 means the job was killed at the memory cap. The queue and the RAM wait can block for minutes, so run long jobs in the background and poll their log.

**Match the program's threads to the pinned CPUs.** The command sees `CAPPED_CPUS`, `CAPPED_MEM` (bytes), `OMP_NUM_THREADS`, `MKL_NUM_THREADS` and `OPENBLAS_NUM_THREADS`. Pass `CAPPED_CPUS` to the program's own flag inside `bash -c`, so it expands after the caps are chosen:

```bash
capped.sh -- bash -c 'ffmpeg -threads "$CAPPED_CPUS" -i in.mov ... out.mp4'
capped.sh --mem 12G -- bash -c 'python -I transcribe.py --threads "$CAPPED_CPUS" ...'   # faster-whisper cpu_threads
```

## Dictation comes first

Desktop dictation always gets the CPU ahead of heavy work (`~/dotfiles/apps/dictation-priority`, installed 19 Dec 2026):

- `capped.sh` scopes land in `background.slice` (`CPUWeight=25`). T3 Code agents sit in `app-t3code-agents.slice` (`CPUWeight=30`). Dictation runs in `dictation.slice` (`CPUWeight=1000`) at nice -10, set by a system76-scheduler rule.
- `dictation-guard.service` freezes every running `capped-*.scope` while dictation records or transcribes. It thaws them 6 s after dictation goes quiet, or after 5 min at most. It only thaws scopes it froze itself, so a scope another agent froze stays frozen. Stopping the service thaws everything it froze. See `dictation-guard status` and `dictation-guard log`.
- A capped job therefore pauses for a few seconds whenever Elhaam dictates. That's expected; don't work around it.
- Undo everything with `~/dotfiles/apps/dictation-priority/install --uninstall`.

## Colab-only rendering

While `colab-gate policy` shows `local-render=off` (Elhaam's Colab-only rule), `capped.sh` refuses local renders: `REELX_FRAMES=local`, `--local` render scripts, `remotion render`, ffmpeg video encodes and `blender -b`. It exits 2 and prints the gateway's reason. Queue the render on Colab with `colab-gate` instead.

## Cap a background unit

Every heavy user timer or service (backups, archive uploads, git syncs) caps its own disk writes. In the `[Service]` section:

```ini
ExecStartPre=-%h/.agents/skills/laptop-compute-caps/scripts/io-cap-self.sh 40M
IOWriteBandwidthMax=/dev/nvme0n1 40M
IOWriteBandwidthMax=/dev/mapper/cryptroot 40M
IOWriteBandwidthMax=/dev/mapper/data-root 40M
```

`io-cap-self.sh` writes `io.max` for the unit's own cgroup on all three layers, and logs to the unit's journal. It never fails the unit. The `IOWriteBandwidthMax=` lines do nothing until the user manager starts with `io` delegated, which happens at the next login after `delegate.conf` was installed. After that, systemd sets the same cap itself. Don't use `IOSchedulingClass=idle` or `Nice=` alone for disk: neither throttles here. To check that a running unit is capped:

```bash
cat /sys/fs/cgroup$(systemctl --user show -p ControlGroup --value <unit>.service)/io.max   # wbps=41943040 on 259:0 252:0 252:1
```

Capped today: `t3-archive`, `untangle-archive`, `content-git-sync`, `content-dashboard` and the disabled `papa-nov21-youtube-delivery`. The `t3-archive` unit lives in its repo. The other units use `io-cap.conf` drop-ins from `~/dotfiles/systemd-user/` (see its README).

## Why these mechanisms

Proven on this machine, 15 Nov 2026: i7-1370P, 20 logical CPUs (6 P-cores with HT are CPUs 0-11, 8 E-cores are 12-19), 62 GiB RAM, 19 GiB swap, cgroup v2.

- Since 19 Dec 2026 the user manager also has the `cpu` controller (`Delegate=pids memory io cpu`), so `CPUWeight=` on user slices, services and scopes is real. Check `/sys/fs/cgroup/<ControlGroup>/cpu.weight`, not `systemctl --user show -p CPUWeight`, which reports the property even when the kernel ignores it. `CPUQuota=` would also work now, but jobs are still capped by pinning (`taskset`) and priority (`nice`) because the governor needs to move CPUs live. RAM is capped by the scope's `MemoryMax`. With `cpu` on, sibling cgroups share CPU by weight, so `nice` only ranks processes within one cgroup.
- `MemorySwapMax=0` makes a job die at its cap instead of pushing the laptop into swap.
- **Disk I/O is the usual cause of lag when CPU and RAM look fine.** On 18 Dec 2026 a capped Remotion render wrote about 26 MB/s (bursts near 200 MB/s) to `/tmp` on the encrypted root. ext4 journal waits (`jbd2_log_wait_commit`, `do_get_write_access`) stalled T3 Code and Edge, pushing system I/O pressure to 70%. Freezing the render dropped it to 0%. Check with `cat /proc/pressure/io` (`some avg10` above ~20 means lag).
- `ionice -c3` and `IOWeight` do nothing here: `nvme0n1` uses `kyber` and iocost is off. Only `io.max` throttles. Writes are attributed at the dm layer (`252:0`, `252:1`), so a limit on `/dev/nvme0n1` alone never applies. That is why `capped.sh` writes `io.max` itself on every layer.
- `io.max` needs the `io` controller delegated to the user manager: `/etc/systemd/system/user@.service.d/delegate.conf` holds `Delegate=pids memory io cpu` (io since 18 Dec 2026, cpu since 19 Dec 2026). `capped.sh` enables `+io` down its own cgroup path and logs `io cap: ...`. If it logs `not delegated`, the write cap is not enforced. A user manager that started before that file existed still ignores `IOWriteBandwidthMax=` until the next login (seen 18 Dec 2026: the property was set, `io.max` stayed empty), which is why `capped.sh` and `io-cap-self.sh` write `io.max` themselves.
- Video and render scratch belongs in RAM (`zero-ssd-video`). The `/dev/shm` `TMPDIR` default covers Remotion frames, puppeteer profiles and ffmpeg temp files.
- Each job's `MemoryMax` is fixed at start, so a running job can hold memory it has not touched yet. `capped.sh` counts that unspent reservation against the next job's budget. A scope whose launcher (the PID in `capped-<lock>-<pid>`) has exited counts only at what it uses now, so an orphaned job that keeps growing can push the machine past the cap.
- The **35 GiB** free-space floor on `/` protects the NVMe SSD from write amplification and sudden latency spikes when free SLC cache shrinks. Both the pre-flight gate and the 2 s governor enforce it and fire `notify-send -u critical` on breach.
- A cap set once at start doesn't hold: in a test on 15 Nov 2026, other load rose mid-run and the machine reached 57.7%, hence the governor. The memory cap stays fixed at its start value.
- The governor can only shrink the job. When other load alone is above 60%, the machine stays above 60% even with the job at 1 CPU.

## Check a running job

Sample the whole machine, not the job:

```bash
a=$(head -1 /proc/stat); sleep 1; b=$(head -1 /proc/stat)
paste -d' ' <(echo "$a") <(echo "$b") | awk '{h=NF/2; for(i=2;i<=9;i++) t+=$(i+h)-$i; d=$(5+h)+$(6+h)-$5-$6; printf "machine CPU %.0f%%\n", 100*(t-d)/t}'
top -bn2 -d1 | grep '%Cpu' | tail -1    # the second frame is a clean 1 s sample
free -g                                  # (total - available) / total stays at or under 0.85
```

If the machine stays above 60% with the job governed down to 1 CPU, or RAM goes above 85%, stop the job and rerun it later through `capped.sh`.

## RAM build cache

`/dev/shm/build` is a 12 GiB tmpfs (`dev-shm-build.mount`, from `~/dotfiles/apps/ram-build-cache/install`). It holds caches only. **Reboot empties it**, so keep source, outputs and any data you need there on disk.

| Path | What uses it |
|---|---|
| `/dev/shm/build/npm`, `yarn`, `pnpm-store` | package caches, set in `~/.npmrc` (npm and bun both read its `cache=`), `~/.yarnrc` and `~/.config/pnpm/config.yaml` |
| `/dev/shm/build/next/<project>` | a Next.js `.next/cache`, linked per project with `ram-next-cache [--replace] <dir>` (stop its dev server first; `--undo` reverses it) |
| `/dev/shm/build/testdb` | throwaway test databases, e.g. `initdb -D /dev/shm/build/testdb/<name>` or a Docker volume bind |

- pnpm and bun hardlink from their cache when it shares a filesystem with `node_modules`. From RAM they copy instead, so an install writes `node_modules` in full. After a reboot the first install downloads again.
- Pages in `/dev/shm` count as used RAM and are charged to the job that wrote them. A capped job filling the cache spends its own `MemoryMax`.
- RAM budget: 12 GiB build cache plus the 16 GiB media folder (`/dev/shm/media`, `zero-ssd-video`) plus about 25 GiB of desktop use fits the 53 GiB cap.
