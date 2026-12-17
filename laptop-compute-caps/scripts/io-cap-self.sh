#!/usr/bin/env bash
# Cap disk writes for the cgroup this script runs in, on every layer under /
# (NVMe, LUKS cryptroot, LVM data-root). Meant for a user unit's ExecStartPre=,
# which runs in the unit's own cgroup, so the cap covers the whole unit:
#
#   ExecStartPre=-%h/.agents/skills/laptop-compute-caps/scripts/io-cap-self.sh 40M
#
# Why not only IOWriteBandwidthMax=: the user manager applies io properties only
# if io was delegated when it started, and a limit on /dev/nvme0n1 alone never
# applies here because writes are attributed at the dm layer. Units should still
# set IOWriteBandwidthMax= on all three nodes so systemd keeps the same cap.
#
# Never fails the unit: problems are logged to stderr (the unit's journal) and
# the script exits 0, so a missing cap can't stop a backup.
set -uo pipefail

limit=${1:-40M}
log() { echo "io-cap-self: $*" >&2; }

if [ "$limit" = off ]; then log "cap disabled"; exit 0; fi
bytes=$(numfmt --from=iec "${limit^^}" 2>/dev/null) || { log "bad size '$limit'; no cap"; exit 0; }
bytes=${bytes%.*}

rel=$(awk -F: '$1 == "0" {print $3; exit}' /proc/self/cgroup)
cg=/sys/fs/cgroup$rel
base=/sys/fs/cgroup/user.slice/user-$(id -u).slice/user@$(id -u).service
case $cg in
  "$base"/*) ;;
  *) log "cgroup $rel is outside the user manager; no cap"; exit 0 ;;
esac
grep -qw io "$base/cgroup.controllers" 2>/dev/null \
  || { log "io controller not delegated to the user manager; write cap NOT enforced"; exit 0; }

# Enable io on every level between the user manager and this cgroup.
dir=$base
IFS=/ read -ra parts <<<"${cg#"$base"/}"
for part in "${parts[@]}"; do
  grep -qw io "$dir/cgroup.subtree_control" 2>/dev/null \
    || echo +io > "$dir/cgroup.subtree_control" 2>/dev/null \
    || log "could not enable io in $dir"
  dir=$dir/$part
done
[ -w "$cg/io.max" ] || { log "$cg/io.max not writable; write cap NOT enforced"; exit 0; }

src=$(findmnt -n -o SOURCE /)
devs=$(lsblk -s -nro MAJ:MIN,TYPE "$src" 2>/dev/null | awk '$2 != "part" {print $1}' | sort -u)
n=0
for d in $devs; do
  echo "$d wbps=$bytes" > "$cg/io.max" 2>/dev/null && n=$((n + 1))
done
log "writes <= $limit/s on $n devices ($(echo $devs)) for $rel"
exit 0
