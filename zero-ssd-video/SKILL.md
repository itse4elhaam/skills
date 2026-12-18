---
name: zero-ssd-video
description: Zero-SSD video pipeline using Google Colab, Google Drive (gdrive: / ~/GoogleDrive), and /dev/shm RAM disk to protect the laptop NVMe SSD from write wear. Use before any video editing, rendering, Remotion build, ffmpeg encode or concat, proxy generation, or vstore media staging task.
---

# Zero-SSD video pipeline

Keep multi-GB video writes off the laptop NVMe SSD. Run heavy video compute in Google Colab straight against Google Drive, and stage unavoidable small local passes in `/dev/shm` RAM disk.

## Routing by workload

| Workload | Compute | Storage / staging | Laptop NVMe writes |
| --- | --- | --- | --- |
| 4K renders, Remotion builds, long `ffmpeg` encodes/concats, proxy generation, batch transcodes | Google Colab via [`colab-gate`](../colab-gateway/SKILL.md) (`L4`/`G4` GPU) | Direct Colab <-> Google Drive (`gdrive:`) | `0 B` |
| Raw footage, project inputs, finished exports, `vstore` archives | None (cloud store) | Google Drive (`gdrive:` / `content:`, 2 TB now, 20 TB mount ahead) | `0 B` |
| Quick local trim, short preview, small mux, `ffprobe`, review downloads, source staging | Laptop via `capped.sh` (if CPU-heavy) | `/dev/shm/media/<job-or-project>` (`tmpfs` in RAM, 16 GiB budget) -> `rclone copyto` to Drive | `0 B` |
| Anything over 2 GiB (a 4K master, a long export) | Google Colab | Colab -> Drive directly; review on `~/GoogleDrive` | `0 B`, never pulled to the laptop |

Never stage multi-GB raw footage, intermediate render frames, Remotion temp assets (`out/`, `.remotion`), proxy transcodes, or 4K exports on the local NVMe SSD (`/tmp`, `~/Videos/editing`, project working dirs, or FUSE cache directories).

## 1. Google Drive is primary storage

Keep all raw footage, project inputs, and finished exports on Google Drive (`gdrive:` and its `content:` alias, 2 TB today and scaling to a 20 TB mount).

- Browse or read inputs from the read-only mount at `~/GoogleDrive` or list with `rclone lsl gdrive:<path>`.
- **Avoid the FUSE VFS cache trap.** Never write multi-GB video files through `rclone mount --vfs-cache-mode writes` or `full`. A cached FUSE mount writes every byte to the local NVMe SSD under `~/.cache/rclone/vfs/` before uploading, burning SSD write endurance even though the destination looks like Google Drive.
- Upload directly from Colab to Drive, or upload small local outputs directly from `/dev/shm` using `rclone copy` / `rclone copyto` (which streams straight over the network without a local VFS cache file).

## 2. Google Colab is primary compute

Run heavy renders, `ffmpeg` encoding and concatenation, Remotion video generation, and large Drive uploads inside Google Colab so zero 4K video bytes touch the laptop SSD.

1. Get a Colab runtime through [`colab-gate`](../colab-gateway/SKILL.md) (`colab-gate acquire --job <name> --gpu-order G4,L4`, or `--cpu`), never `colab new` directly, and release it with `colab-gate release` when done.
2. Pull inputs from `gdrive:` inside Colab, render on Colab's ephemeral storage, and push finished exports straight to `gdrive:`.
3. Verify the uploaded export from the laptop with `rclone lsl "gdrive:<dest>"` or `rclone md5sum` instead of downloading multi-GB exports back to local disk.
4. In the content repo, `colab_batch.push_remote_to_drive` does steps 2-3 for one output and waits for Drive's md5 to match the VM's. `pull_or_render` refuses to download anything over 2 GiB (`COLAB_MAX_PULL_GB`).

## 3. RAM disk (`/dev/shm`) for small local passes

When a local quick preview, short trim, small `ffmpeg` mux, review download or source copy is unavoidable on the laptop (62 GiB RAM, 32 GiB `/dev/shm` tmpfs), stage every file in `/dev/shm/media/<job-name>`. Writes to `/dev/shm` stay in RAM, cause zero NVMe wear, and run faster than disk. Keep all of `/dev/shm/media` under **16 GiB** so it can never breach the RAM cap.

In the content repo, `vstore` does this for you: `vstore stage content:<path> --project P` (source into RAM, md5-checked), `vstore render` (output and `TMPDIR` in RAM), `vstore pull` (review copy into RAM), `vstore push` (upload, then free), and `vstore clear --project P` (free only what Drive verifiably holds). `scripts/ramstage.py status` shows the budget. For prep or bake scripts run outside `vstore render`, set `CONTENT_MEDIA=$(python3 scripts/ramstage.py path P)` so the whole media root is in RAM. See its `STORAGE.md`.

1. **Check RAM headroom before staging.** Keep total machine RAM at or under `laptop-compute-caps`'s `70%` ceiling (`(total - available) / total <= 0.70`, or the active away-mode tier cap from `detect_away.py --short`), counting the files you are about to stage, and keep `du -sh /dev/shm/media` plus them under 16 GiB:

   ```bash
   df -h /dev/shm && free -g && du -sh /dev/shm/media
   ```

   If the staged files plus encoder memory would break either limit or exceed free space in `/dev/shm`, stop and move the job to Google Colab. Never fall back to the SSD.

2. **Stage in a named directory:**

   ```bash
   job_dir="/dev/shm/media/<job-name>"
   mkdir -p "$job_dir"
   ```

   Point `TMPDIR="$job_dir"`, `ffmpeg` inputs/outputs, and any temp frames into `$job_dir`.

3. **Upload, verify, and wipe immediately:**

   ```bash
   timeout 3600 rclone copyto "$job_dir/out.mp4" "gdrive:<dest>/out.mp4" --stats 30s
   rclone lsl "gdrive:<dest>/out.mp4"
   rm -rf "$job_dir"
   ```

   Delete `$job_dir` once the Drive copy's md5 matches (`rclone lsjson --hash`, or `rclone check`), so RAM is returned right away. On failure, keep any output that has no Drive copy yet: RAM is lost on reboot, so upload it or rebuild it, but don't `rm -rf` a final that exists nowhere else. Pure scratch (frames, temp files) can go in a `trap ... EXIT`.

## 4. Pair with `laptop-compute-caps`

Any CPU-heavy local video command (even when staging in `/dev/shm`) must run through `~/.agents/skills/laptop-compute-caps/scripts/capped.sh`:

```bash
~/.agents/skills/laptop-compute-caps/scripts/capped.sh -- bash -c '
  ffmpeg -threads "$CAPPED_CPUS" -i /dev/shm/job/in.mp4 -c:v libx264 /dev/shm/job/out.mp4
'
```

`capped.sh` enforces:
- Active CPU and RAM caps (`60%` CPU / `70%` RAM at desk, progressive curve when away).
- The hard **35 GiB** free-space floor on `/` (`--min-free-gb 35`). Never lower or bypass this floor.
- Cgroup v2 NVMe I/O throttling (`IOWeight=10`, `IOWriteBandwidthMax=/dev/nvme0n1 150M`) if anything must touch local disk.
