#!/usr/bin/env bash
# Run one heavy command on this laptop inside Elhaam's progressive compute caps:
#   - Active, mic/dictation active (within 90s), or unlocked idle < 15m: 70% CPU / 85% RAM (60% before 2026-12-25).
#   - Unlocked idle 15-20m: 70% CPU / 85% RAM.
#   - Unlocked idle 20-25m: 85% CPU / 85% RAM.
#   - Screen locked (immediately) or unlocked idle >= 25m: 100% CPU / 85% RAM,
#     thermally governed (steps down if CPU >= 85 C or NVMe composite >= 62 C),
#     with disk >= 35 GiB hard floor and battery > 20% guardrails.
#   - Instant snap-back: governor polls every 2 s and immediately re-pins all
#     PIDs/threads in cgroup.procs back to <= 70% CPU on unlock/input/mic, and
#     stops the job + sends a critical desktop notification if / drops below
#     the free-space floor (default 35 GiB).
#
# Two queues run side by side: 'heavy' (default) and 'mem' (--lock mem: memory-heavy,
# CPU-light work such as dev servers, type-checkers and test DBs; 2 CPUs unless --cpus).
# Order: check free disk floor, queue on a flock, wait while RAM use is above the
# start gate or other capped jobs' unspent MemoryMax leaves under 1 GiB, sample the current load, compute the caps, run the command in a
# systemd user scope (MemoryMax, no swap, cgroup v2 IOWeight + IOWriteBandwidthMax
# on the root block device with safe fallback), pinned with taskset to the
# least-busy CPUs, at nice 19 / ionice idle, while a 2 s governor shrinks or
# regrows the CPU set as load, tier, temps, and free disk space move.
# Caps and governor changes go to stderr. Exits with the command's exit code (137: killed at the cap).
set -euo pipefail

usage() {
  cat >&2 <<'EOF'
usage: capped.sh [--cpus N] [--mem SIZE] [--lock NAME] [--min-free-gb N] [--io-write-max SIZE|off] [--io-weight N] [--tmp shm|disk] -- <cmd...>
  --cpus N              upper bound of at most N CPUs (default: progressive 60/70/85/100% tier)
  --mem SIZE            at most SIZE, IEC suffix K/M/G/T, e.g. 512M, 12G (default: 85% of RAM minus
                        used, minus the unspent MemoryMax of other running capped jobs; queues
                        other than 'mem' leave min(12 GiB, a third) of that for the 'mem' queue)
  --lock NAME           queue name (default: heavy, shared by every agent). 'mem' is the second
                        queue for memory-heavy, CPU-light jobs; it defaults to --cpus 2
  --min-free-gb N       hard free-space floor on / in GiB; refuses to start and stops running job below N (default: 35; 0 disables)
  --io-write-max SIZE   write cap (bytes/s) on every layer of the root disk stack (NVMe, LUKS, LVM),
                        e.g. 40M, or 'off' (default: 40M). Written straight into the scope's io.max.
  --io-weight N         cgroup v2 io.weight 1..10000 (default: 10; only acts if iocost is enabled)
  --tmp shm|disk        where TMPDIR points: shm = /dev/shm/capped-<lock>-<pid> in RAM, counted
                        against the job's memory cap and removed on exit (default: shm)
The command sees CAPPED_CPUS, CAPPED_MEM (bytes) and OMP/MKL/OPENBLAS_NUM_THREADS.
EOF
  exit "${1:-0}"
}
log() { echo "capped: $*" >&2; }
die() { log "$*"; exit 2; }

want_cpus='' want_mem='' lock=heavy min_free_gb=35 io_write_max=40M io_weight=10 tmp_mode=shm
while [ $# -gt 0 ]; do
  case $1 in
    --cpus|--mem|--lock|--min-free-gb|--io-write-max|--io-weight|--tmp) [ $# -ge 2 ] || die "$1 needs a value" ;;&
    --cpus)         want_cpus=$2;    shift 2 ;;
    --mem)          want_mem=$2;     shift 2 ;;
    --lock)         lock=$2;         shift 2 ;;
    --min-free-gb)  min_free_gb=$2;  shift 2 ;;
    --io-write-max) io_write_max=$2; shift 2 ;;
    --io-weight)    io_weight=$2;    shift 2 ;;
    --tmp)          tmp_mode=$2;     shift 2 ;;
    -h|--help) usage 0 ;;
    --) shift; break ;;
    *) die "unknown option '$1'; put the command after --" ;;
  esac
done
[ $# -gt 0 ] || usage 2
# Colab-only rendering (colab-gate policy local-render=off): refuse local renders here too.
# The classifier lives in colab-gate; a missing gate or any error other than exit 3 allows.
gate=${COLAB_GATE_BIN:-$(command -v colab-gate 2>/dev/null || true)}
if [ -n "$gate" ]; then
  render_env=''
  [ -n "${REELX_FRAMES:-}" ] && render_env+="REELX_FRAMES=$REELX_FRAMES "
  [ -n "${LOCAL_RENDER:-}" ] && render_env+="LOCAL_RENDER=$LOCAL_RENDER "
  gate_rc=0
  timeout 10 "$gate" local-ok --command "${render_env}capped.sh -- $*" || gate_rc=$?
  [ "$gate_rc" -ne 3 ] || die "refused: local rendering is off (render on Colab through colab-gate)"
fi
if [ -n "$want_cpus" ]; then
  [[ $want_cpus =~ ^[1-9][0-9]*$ ]] || die "--cpus wants a positive integer, got '$want_cpus'"
fi
if [ -n "$want_mem" ]; then
  want_mem_b=$(numfmt --from=iec "${want_mem^^}" 2>/dev/null) || die "--mem wants a size like 512M or 12G, got '$want_mem'"
  want_mem_b=${want_mem_b%.*}
fi
[[ $lock =~ ^[A-Za-z0-9._-]+$ ]] || die "--lock wants a plain name, got '$lock'"
# The 'mem' queue runs beside the heavy job, so it stays CPU-light unless asked.
[ "$lock" != mem ] || [ -n "$want_cpus" ] || want_cpus=2
[[ $min_free_gb =~ ^[0-9]+$ ]] || die "--min-free-gb wants a non-negative integer, got '$min_free_gb'"
[[ $io_weight =~ ^[1-9][0-9]*$ ]] && [ "$io_weight" -le 10000 ] || die "--io-weight wants an integer 1..10000, got '$io_weight'"
[[ $tmp_mode =~ ^(shm|disk)$ ]] || die "--tmp wants shm or disk, got '$tmp_mode'"
if [ "$io_write_max" != "off" ]; then
  numfmt --from=iec "${io_write_max^^}" >/dev/null 2>&1 || die "--io-write-max wants a size like 150M or 'off', got '$io_write_max'"
fi

# Ensure session D-Bus is reachable from background/subagent shells.
if [ -z "${DBUS_SESSION_BUS_ADDRESS:-}" ]; then
  _bus_path="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/bus"
  if [ -S "$_bus_path" ]; then
    export DBUS_SESSION_BUS_ADDRESS="unix:path=$_bus_path"
  fi
fi

dictation_history="${XDG_DATA_HOME:-$HOME/.local/share}/desktop-dictation/history.json"

mic_or_dictation_active() {
  local out src_lines line name state mtime now
  if out=$(pactl list short source-outputs 2>/dev/null) && [ -n "$out" ]; then
    return 0
  fi
  if src_lines=$(pactl list short sources 2>/dev/null); then
    while IFS= read -r line; do
      [ -n "$line" ] || continue
      name=$(awk '{print $2}' <<<"$line")
      state=$(awk '{print toupper($NF)}' <<<"$line")
      if [[ "$name" != *.monitor && "$state" == "RUNNING" ]]; then
        return 0
      fi
    done <<<"$src_lines"
  fi
  if [ -f "$dictation_history" ]; then
    mtime=$(stat -c %Y "$dictation_history" 2>/dev/null || echo 0)
    now=$(date +%s)
    if [ "$mtime" -gt 0 ] && [ $(( now - mtime )) -le 90 ]; then
      return 0
    fi
  fi
  return 1
}

free_disk_gb() {
  df -Pk / 2>/dev/null | awk 'NR==2 {print int($4 / 1048576)}' || true
}

notify_disk_critical() {
  local avail_gb="$1" phase="$2"
  local title="NVMe disk space critical (${avail_gb} GiB free < ${min_free_gb} GiB floor)"
  local body="capped.sh (${lock}): ${phase}. Free space on / is ${avail_gb} GiB (hard floor ${min_free_gb} GiB to prevent NVMe write amplification)."
  log "CRITICAL: $title — $body"
  if command -v notify-send >/dev/null 2>&1; then
    notify-send -u critical -a "laptop-compute-caps" "$title" "$body" 2>/dev/null || true
  fi
}

detect_root_block_dev() {
  local src disk
  src=$(findmnt -n -o SOURCE / 2>/dev/null || true)
  [ -n "$src" ] || return 1
  disk=$(lsblk -s -no PATH,TYPE "$src" 2>/dev/null | awk '$2 == "disk" {print $1; exit}' || true)
  if [ -n "$disk" ] && [ -b "$disk" ]; then
    printf '%s\n' "$disk"
    return 0
  fi
  if [ -b "$src" ]; then
    printf '%s\n' "$src"
    return 0
  fi
  return 1
}

# Every block device under / (disk, partition, LUKS, LVM), as MAJ:MIN. Writes are
# attributed at the dm layer, so a limit on the raw NVMe alone never applies.
root_stack_devs() {
  local src
  src=$(findmnt -n -o SOURCE / 2>/dev/null) || return 0
  lsblk -s -nro MAJ:MIN,TYPE "$src" 2>/dev/null | awk '$2 != "part" {print $1}' | sort -u
}

# Enforce the I/O caps by writing the scope's io.max / io.weight directly.
# systemd's IOWriteBandwidthMax only reaches the kernel if the user manager
# had io delegated when it started, and it targets one device, so do it here.
apply_io_limits() {
  local cg=$1 base dir rel part bytes d n=0
  base="/sys/fs/cgroup/user.slice/user-$(id -u).slice/user@$(id -u).service"
  grep -qw io "$base/cgroup.controllers" 2>/dev/null || { log "io cap: io controller not delegated (see SKILL.md); write cap NOT enforced"; return 0; }
  dir=$base; rel=${cg#"$base"/}
  IFS=/ read -ra parts <<<"$rel"
  for part in "${parts[@]}"; do
    grep -qw io "$dir/cgroup.subtree_control" 2>/dev/null || echo +io > "$dir/cgroup.subtree_control" 2>/dev/null || true
    dir="$dir/$part"
  done
  [ -w "$cg/io.weight" ] && echo "default $io_weight" > "$cg/io.weight" 2>/dev/null
  if [ "$io_write_max" != "off" ] && [ -w "$cg/io.max" ]; then
    bytes=$(numfmt --from=iec "${io_write_max^^}"); bytes=${bytes%.*}
    for d in $(root_stack_devs); do echo "$d wbps=$bytes" > "$cg/io.max" 2>/dev/null && n=$((n + 1)); done
  fi
  log "io cap: $( [ "$n" -gt 0 ] && echo "writes <= $io_write_max/s on $n devices ($(root_stack_devs | paste -sd' '))" || echo "io.max not set")"
}

guardrails_tripped() {
  local free_gib d ps_type ac_online='' batt_pct=''
  free_gib=$(free_disk_gb)
  if [ "$min_free_gb" -gt 0 ] && [[ "$free_gib" =~ ^[0-9]+$ ]] && [ "$free_gib" -lt "$min_free_gb" ]; then
    return 0
  fi
  for d in /sys/class/power_supply/*; do
    [ -r "$d/type" ] || continue
    read -r ps_type < "$d/type"
    if [ "$ps_type" = "Mains" ] && [ -r "$d/online" ]; then
      read -r ac_online < "$d/online"
    elif [ "$ps_type" = "Battery" ] && [ -z "$batt_pct" ] && [ -r "$d/capacity" ]; then
      read -r batt_pct < "$d/capacity"
    fi
  done
  if [ "$ac_online" = "0" ] && [[ "$batt_pct" =~ ^[0-9]+$ ]] && [ "$batt_pct" -le 20 ]; then
    return 0
  fi
  return 1
}

# At-desk tier, also the fail-safe if presence probes are unavailable.
# 70% is 14 of 20 CPUs, the same as the agents' own limit (Elhaam, 2026-12-25: "stay until 14 for now"). It was 60%.
DESK_TIER='capped_70 70 85'

# Print "<tier> <cpu_pct> <ram_pct>" according to Elhaam's progressive curve.
# Fails safe to "$DESK_TIER" if presence probes are unavailable.
query_compute_tier() {
  local locked idle_raw idle_ms
  locked=$(gdbus call --session --dest org.gnome.ScreenSaver \
    --object-path /org/gnome/ScreenSaver \
    --method org.gnome.ScreenSaver.GetActive 2>/dev/null || true)

  if [[ "$locked" == *"(true,)"* ]]; then
    if guardrails_tripped; then
      printf 'throttled_away 50 85\n'
    else
      printf 'max_100 100 85\n'
    fi
    return 0
  fi

  if [[ "$locked" != *"(false,)"* ]]; then
    printf '%s\n' "$DESK_TIER"
    return 0
  fi

  idle_raw=$(gdbus call --session --dest org.gnome.Mutter.IdleMonitor \
    --object-path /org/gnome/Mutter/IdleMonitor/Core \
    --method org.gnome.Mutter.IdleMonitor.GetIdletime 2>/dev/null || true)
  idle_ms=$(awk '{for (i=1; i<=NF; i++) if ($i ~ /^[0-9]+,?$/) {gsub(/[^0-9]/, "", $i); print $i; exit}}' <<<"$idle_raw")
  if [[ ! "$idle_ms" =~ ^[0-9]+$ ]]; then
    printf '%s\n' "$DESK_TIER"
    return 0
  fi

  # Instant snap-back on active input (< 5s) or unlocked idle < 15m (900000ms).
  if [ "$idle_ms" -lt 5000 ] || [ "$idle_ms" -lt 900000 ]; then
    printf '%s\n' "$DESK_TIER"
    return 0
  fi

  if mic_or_dictation_active; then
    printf '%s\n' "$DESK_TIER"
    return 0
  fi

  if guardrails_tripped; then
    printf 'throttled_away 50 85\n'
    return 0
  fi

  if [ "$idle_ms" -ge 1500000 ]; then
    printf 'max_100 100 85\n'
  elif [ "$idle_ms" -ge 1200000 ]; then
    printf 'ramp_85 85 85\n'
  else
    printf 'ramp_70 70 85\n'
  fi
}

# Read CPU package temp and NVMe composite temp in integer degrees C (0 if unreadable).
read_temps_c() {
  local cpu=0 nvme=0 d name f label val
  for d in /sys/class/hwmon/hwmon*; do
    [ -r "$d/name" ] || continue
    read -r name < "$d/name"
    if [ "$name" = "coretemp" ]; then
      for f in "$d"/temp*_label; do
        [ -r "$f" ] || continue
        read -r label < "$f"
        if [ "$label" = "Package id 0" ] && [ -r "${f%_label}_input" ]; then
          read -r val < "${f%_label}_input"
          cpu=$(( val / 1000 ))
          break
        fi
      done
      if [ "$cpu" -eq 0 ] && [ -r "$d/temp1_input" ]; then
        read -r val < "$d/temp1_input"
        cpu=$(( val / 1000 ))
      fi
    elif [ "$name" = "nvme" ]; then
      for f in "$d"/temp*_label; do
        [ -r "$f" ] || continue
        read -r label < "$f"
        if [ "$label" = "Composite" ] && [ -r "${f%_label}_input" ]; then
          read -r val < "${f%_label}_input"
          nvme=$(( val / 1000 ))
          break
        fi
      done
      if [ "$nvme" -eq 0 ] && [ -r "$d/temp1_input" ]; then
        read -r val < "$d/temp1_input"
        nvme=$(( val / 1000 ))
      fi
    fi
  done
  printf '%d %d\n' "$cpu" "$nvme"
}

# 0. Hard free-disk-space floor on / to protect NVMe SSD health.
start_free_gb=$(free_disk_gb)
if [ "$min_free_gb" -gt 0 ] && [[ "$start_free_gb" =~ ^[0-9]+$ ]] && [ "$start_free_gb" -lt "$min_free_gb" ]; then
  notify_disk_critical "$start_free_gb" "refusing to start heavy job"
  exit 2
fi

# 1. One capped job at a time per queue. The lock lives in this shell, not the command.
lock_dir=${XDG_CACHE_HOME:-$HOME/.cache}/capped
mkdir -p "$lock_dir"
exec 9>"$lock_dir/$lock.lock"
if ! flock -n 9; then
  log "waiting for the '$lock' queue"
  flock 9
fi

read -r start_tier cpu_cap_pct ram_cap_pct < <(query_compute_tier)
ram_wait_pct=$(( ram_cap_pct - 10 ))
mode_label="$start_tier"

# 2. Wait while the machine's RAM use (total - available) is above the start gate,
#    or while other capped jobs' unspent MemoryMax leaves less than 1 GiB under the cap.
mem_used_pct() { awk '/^MemTotal:/{t=$2} /^MemAvailable:/{a=$2} END{printf "%d", (t-a)*100/t}' /proc/meminfo; }
# Bytes other running capped jobs may still claim: their MemoryMax minus what they use now.
# Only scopes whose launcher (the PID in capped-<lock>-<pid>) is alive count; an orphaned
# scope counts at what it uses now, which is already in MemAvailable.
capped_reserved() {
  local base d max cur r=0 pid
  base="/sys/fs/cgroup/user.slice/user-$(id -u).slice/user@$(id -u).service"
  for d in "$base"/capped-*.scope "$base"/*/capped-*.scope; do
    [ -r "$d/memory.max" ] && [ -r "$d/memory.current" ] || continue
    pid=${d##*-}; pid=${pid%.scope}
    [[ $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null || continue
    read -r max < "$d/memory.max"; read -r cur < "$d/memory.current"
    if [[ $max =~ ^[0-9]+$ ]] && [ "$max" -gt "$cur" ]; then r=$(( r + max - cur )); fi
  done
  echo "$r"
}
# Bytes this job may take: cap minus used minus what other capped jobs reserved.
mem_budget_now() {
  local total avail
  read -r total avail < <(awk '/^MemTotal:/{t=$2} /^MemAvailable:/{a=$2} END{printf "%.0f %.0f\n", t*1024, a*1024}' /proc/meminfo)
  echo $(( total * ram_cap_pct / 100 - (total - avail) - $(capped_reserved) ))
}
while [ "$(mem_used_pct)" -gt "$ram_wait_pct" ] || [ "$(mem_budget_now)" -lt $(( 1 << 30 )) ]; do
  log "RAM $(mem_used_pct)% used (start gate ${ram_wait_pct}%), $(( $(capped_reserved) >> 30 )) GiB held by other capped jobs; waiting"
  sleep 30
done

# 3. Sample CPU load for 1.5 s. Busy = everything but idle and iowait; guest time
#    is already inside user/nice, so only fields 2..9 (user..steal) count.
a=$(grep '^cpu' /proc/stat); sleep 1.5; b=$(grep '^cpu' /proc/stat)
sample=$(paste -d' ' <(echo "$a") <(echo "$b") | awk '{
  h = NF / 2; dt = 0
  for (i = 2; i <= 9; i++) dt += $(i + h) - $i
  di = ($(5 + h) + $(6 + h)) - ($5 + $6)
  busy = dt > 0 ? (dt - di) / dt : 0
  if ($1 == "cpu") printf "all %.4f\n", busy; else printf "%s %.4f\n", substr($1, 4), busy
}')
ncpu=$(grep -c '^cpu[0-9]' /proc/stat)
busy=$(awk '$1 == "all" {print $2}' <<<"$sample")
busy_cpus=$(awk -v b="$busy" -v n="$ncpu" 'BEGIN {x = b * n; c = int(x); if (x > c) c++; print c}')
cpu_limit=$(( ncpu * cpu_cap_pct / 100 ))
[ "$cpu_limit" -ge 1 ] || cpu_limit=1
cpu_budget=$(( cpu_limit - busy_cpus ))
[ "$cpu_budget" -ge 1 ] || cpu_budget=1
cpus=$cpu_budget
if [ -n "$want_cpus" ] && [ "$want_cpus" -lt "$cpus" ]; then cpus=$want_cpus; fi
order=$(awk '$1 != "all"' <<<"$sample" | sort -k2,2g -k1,1n | cut -d' ' -f1 | paste -sd' ')   # idlest first
pick() { tr ' ' '\n' <<<"$order" | awk -v n="$1" 'NR <= n' | sort -n | paste -sd,; }
cpulist=$(pick "$cpus")

read -r total avail < <(awk '/^MemTotal:/{t=$2} /^MemAvailable:/{a=$2} END{printf "%.0f %.0f\n", t*1024, a*1024}' /proc/meminfo)
used=$(( total - avail ))
reserved=$(capped_reserved)
mem_budget=$(( total * ram_cap_pct / 100 - used - reserved ))
[ "$mem_budget" -gt 0 ] || die "RAM is already above ${ram_cap_pct}% used (counting other capped jobs' MemoryMax); nothing left to give"
mem=$mem_budget
# Every queue but 'mem' leaves min(12 GiB, a third of its budget) unclaimed, so a
# memory-heavy, CPU-light job on the 'mem' queue can still start beside it.
if [ "$lock" != mem ] && [ -z "$want_mem" ]; then
  keep=$(( 12 << 30 )); [ "$keep" -le $(( mem_budget / 3 )) ] || keep=$(( mem_budget / 3 ))
  mem=$(( mem_budget - keep ))
fi
if [ -n "$want_mem" ] && [ "$want_mem_b" -lt "$mem" ]; then mem=$want_mem_b; fi

# Probe cgroup v2 I/O throttling properties (with safe fallback if unsupported).
io_props=()
io_desc=()
if systemd-run --user --scope --quiet --collect -p "IOWeight=$io_weight" true 2>/dev/null; then
  io_props+=(-p "IOWeight=$io_weight")
  io_desc+=("IOWeight=$io_weight")
fi
root_dev=$(detect_root_block_dev || true)
if [ -n "$root_dev" ] && [ "$io_write_max" != "off" ]; then
  if systemd-run --user --scope --quiet --collect -p "IOWriteBandwidthMax=$root_dev $io_write_max" true 2>/dev/null; then
    io_props+=(-p "IOWriteBandwidthMax=$root_dev $io_write_max")
    io_desc+=("IOWriteBandwidthMax=$root_dev $io_write_max")
  fi
fi
user_cg_ctrls="/sys/fs/cgroup/user.slice/user-$(id -u).slice/user@$(id -u).service/cgroup.controllers"
io_ctrl_note="cgroup v2 io not delegated in user@.service"
if [ -r "$user_cg_ctrls" ] && grep -qw 'io' "$user_cg_ctrls"; then
  io_ctrl_note="cgroup v2 io active"
fi
io_summary="ionice idle"
if [ "${#io_desc[@]}" -gt 0 ]; then
  io_joined=$(printf ', %s' "${io_desc[@]}")
  io_summary="${io_joined#, } ($io_ctrl_note) + ionice idle"
fi

iec() { numfmt --to=iec --format=%.1f "$1"; }
asked=''
[ -n "$want_cpus" ] && asked+=" asked $want_cpus CPUs,"
[ -n "$want_mem" ] && asked+=" asked $want_mem RAM,"
log "mode: $mode_label (cap ${cpu_cap_pct}% CPU / ${ram_cap_pct}% RAM); machine now: CPU $(awk -v b="$busy" 'BEGIN{printf "%.0f", b*100}')% ($busy_cpus of $ncpu CPUs busy), RAM $(( used * 100 / total ))% of $(iec "$total") used ($(iec "$reserved") more held by other capped jobs), disk / ${start_free_gb:-?} GiB free (floor ${min_free_gb} GiB)"
log "job gets: $cpus CPUs [$cpulist], $(iec "$mem") RAM, no swap, nice 19, $io_summary;$asked budget $cpu_budget CPUs / $(iec "$mem_budget"), queue '$lock', CPU+thermal+disk governor every 2 s"

# 4. Live CPU + thermal governor. Every 2 s it measures whole-machine CPU,
#    progressive away tier (70% -> 85% -> 100%), and CPU/NVMe temps.
#    On return (unlock/input/mic), it immediately snaps all PIDs/threads in
#    cgroup.procs back to <= 70% CPU. Above target or thermal limit (CPU >= 85 C
#    or NVMe >= 62 C), it shrinks the job; below the low band and cool
#    (CPU < 80 C and NVMe < 58 C), it grows back up to the active tier's ceiling
#    (capped by --cpus if given).
unit="capped-$lock-$$"
machine_ticks() { awk '/^cpu /{t = 0; for (i = 2; i <= 9; i++) t += $i; print t, $5 + $6}' /proc/stat; }
govern() {
  set +e
  local cg='' k=$cpus new list pm drop p t0 i0 t1 i1 nap=''
  local tier cpu_pct _ram_pct hi lo ceiling cpu_c nvme_c hot cool reason avail_gb
  trap 'kill "$nap" 2>/dev/null; exit 0' TERM
  for _ in $(seq 50); do
    cg=$(systemctl --user show -p ControlGroup --value "$unit.scope" 2>/dev/null)
    [ -n "$cg" ] && [ -e "/sys/fs/cgroup$cg/cgroup.procs" ] && break
    cg=''; sleep 0.2
  done
  [ -n "$cg" ] || return 0
  cg=/sys/fs/cgroup$cg
  apply_io_limits "$cg"
  read -r t0 i0 < <(machine_ticks)
  while kill -0 $$ 2>/dev/null && [ -e "$cg/cgroup.procs" ]; do
    sleep 2 & nap=$!; wait "$nap"
    if [ "$min_free_gb" -gt 0 ]; then
      avail_gb=$(free_disk_gb)
      if [[ "$avail_gb" =~ ^[0-9]+$ ]] && [ "$avail_gb" -lt "$min_free_gb" ]; then
        notify_disk_critical "$avail_gb" "stopping running job to protect NVMe SSD"
        systemctl --user kill --signal=TERM "$unit.scope" 2>/dev/null || true
        while read -r p; do kill -TERM "$p" 2>/dev/null || true; done < "$cg/cgroup.procs" 2>/dev/null
        sleep 3
        if [ -e "$cg/cgroup.procs" ]; then
          systemctl --user kill --signal=KILL "$unit.scope" 2>/dev/null || true
          while read -r p; do kill -KILL "$p" 2>/dev/null || true; done < "$cg/cgroup.procs" 2>/dev/null
        fi
        return 0
      fi
    fi
    read -r t1 i1 < <(machine_ticks)
    [ "$t1" -gt "$t0" ] || continue
    pm=$(( (t1 - t0 - (i1 - i0)) * 1000 / (t1 - t0) )); t0=$t1 i0=$i1   # machine busy, per mille
    read -r tier cpu_pct _ram_pct < <(query_compute_tier)
    if [ "$cpu_pct" -ge 100 ]; then
      hi=1001; lo=1001
      ceiling=$ncpu
    else
      hi=$(( cpu_pct * 10 ))
      lo=$(( (cpu_pct - 10) * 10 ))
      ceiling=$(( ncpu * cpu_pct / 100 ))
    fi
    [ "$ceiling" -ge 1 ] || ceiling=1
    if [ -n "$want_cpus" ] && [ "$want_cpus" -lt "$ceiling" ]; then
      ceiling=$want_cpus
    fi
    read -r cpu_c nvme_c < <(read_temps_c)
    hot=0; cool=1
    if [ "$cpu_c" -ge 85 ] || [ "$nvme_c" -ge 62 ]; then hot=1; fi
    if [ "$cpu_c" -ge 80 ] || [ "$nvme_c" -ge 58 ]; then cool=0; fi

    new=$k
    reason=''
    if [ "$k" -gt "$ceiling" ]; then
      new=$ceiling
      reason="snap-back ($tier)"
      if [ "$hot" -eq 1 ] && [ "$new" -gt 1 ]; then
        new=$(( new - 1 ))
        reason="snap-back ($tier) + thermal CPU ${cpu_c}C NVMe ${nvme_c}C"
      fi
    elif [ "$hot" -eq 1 ]; then
      new=$(( k - 1 )); [ "$new" -ge 1 ] || new=1
      reason="thermal CPU ${cpu_c}C NVMe ${nvme_c}C"
    elif [ "$pm" -gt "$hi" ]; then
      drop=$(( ((pm - hi) * ncpu + 999) / 1000 ))
      new=$(( k - drop )); [ "$new" -ge 1 ] || new=1
      reason="load ($tier)"
    elif [ "$pm" -lt "$lo" ] && [ "$k" -lt "$ceiling" ] && [ "$cool" -eq 1 ]; then
      new=$(( k + 1 ))
      reason="$tier headroom"
    fi
    [ "$new" -ne "$k" ] || continue
    list=$(pick "$new")
    while read -r p; do taskset -acp "$list" "$p" >/dev/null 2>&1; done < "$cg/cgroup.procs" 2>/dev/null
    log "$(date +%T) machine $(( pm / 10 )).$(( pm % 10 ))% (CPU ${cpu_c}C, NVMe ${nvme_c}C, $reason): job $k -> $new CPUs [$list]"
    k=$new
  done
}

# 5. Run. Refuse to run uncapped if the scope can't be made.
systemd-run --user --scope --quiet --collect -p MemoryMax=64M true 2>/dev/null \
  || die "cannot create a systemd user scope (no user bus?); refusing to run without a memory cap"
export CAPPED_CPUS=$cpus CAPPED_MEM=$mem
scratch=''
if [ "$tmp_mode" = shm ] && [ -d /dev/shm ]; then
  scratch=/dev/shm/capped-$lock-$$
  mkdir -p "$scratch" && export TMPDIR=$scratch TMP=$scratch TEMP=$scratch
  log "TMPDIR=$scratch (RAM, counts against the memory cap; --tmp disk to opt out)"
fi
export OMP_NUM_THREADS=$cpus MKL_NUM_THREADS=$cpus OPENBLAS_NUM_THREADS=$cpus
govern 9>&- </dev/null >&2 &
gov=$!
trap 'kill "$gov" 2>/dev/null || true; [ -n "$scratch" ] && rm -rf "$scratch"' EXIT
rc=0
# Land in the low-weight background.slice (dictation-priority) when it exists.
slice_args=()
if systemctl --user cat background.slice >/dev/null 2>&1; then
  slice_args=(--slice=background.slice)
  log "slice: background.slice (CPUWeight 25; dictation-guard freezes capped-* scopes while dictating)"
fi
systemd-run --user --scope --quiet --collect --unit="$unit" "${slice_args[@]}" \
  -p MemoryMax="$mem" -p MemorySwapMax=0 "${io_props[@]}" -- \
  taskset -c "$cpulist" nice -n 19 ionice -c3 "$@" 9>&- || rc=$?
kill "$gov" 2>/dev/null; wait "$gov" 2>/dev/null || true
if [ "$rc" -eq 137 ]; then
  log "exit 137: killed (SIGKILL), most likely at the $(iec "$mem") memory cap"
else
  log "exit $rc"
fi
exit "$rc"
