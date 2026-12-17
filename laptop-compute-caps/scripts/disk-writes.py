#!/usr/bin/env python3
"""Who wrote to disk: a once-a-minute per-cgroup write log and a report.

    disk-writes.py daemon            # run by disk-writes.service; samples every 60 s
    disk-writes.py report [MINUTES]  # who wrote in the last MINUTES (default 10)
    disk-writes.py live [SECONDS]    # sample right now for SECONDS (default 10), no log needed

Each sample reads io.stat for every cgroup under /sys/fs/cgroup and keeps the
bytes written to the filesystem device under / (the top dm device, data-root).
The NVMe and cryptroot layers report the same bytes again, so only one device
counts. A parent's io.stat includes its children, so the log records each leaf's
delta, plus "<parent>/(exited)" for writes by children that ended between samples
(a oneshot timer job) and "(kernel)" for root writes no cgroup accounts for
(journal commits, dm-crypt). Deltas under 1 MiB are dropped.

Cost: one pass over ~170 small sysfs files a minute and one appended JSON line
(~0.3 KB). The log rotates at 1 MiB with one old file kept, about a week.
"""

from __future__ import annotations

import json
import os
import signal
import sys
import time
from pathlib import Path

CGROOT = Path("/sys/fs/cgroup")
STATE_DIR = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "disk-writes"
LOG = STATE_DIR / "writes.jsonl"
INTERVAL_S = 60
MIN_DELTA = 1 << 20
ROTATE_BYTES = 1 << 20
USER_PREFIX = f"user.slice/user-{os.getuid()}.slice/user@{os.getuid()}.service/"


def root_fs_device() -> str:
    """MAJ:MIN of the block device mounted at / (data-root on this laptop)."""
    st = os.stat("/")
    return f"{os.major(st.st_dev)}:{os.minor(st.st_dev)}"


def sample(dev: str) -> dict[str, int]:
    """Bytes written to `dev` per cgroup path ('' is the root cgroup)."""
    out: dict[str, int] = {}
    for dirpath, dirnames, filenames in os.walk(CGROOT):
        if "io.stat" not in filenames:
            continue
        try:
            text = Path(dirpath, "io.stat").read_text()
        except OSError:
            continue
        for line in text.splitlines():
            if line.startswith(dev + " "):
                for field in line.split()[1:]:
                    if field.startswith("wbytes="):
                        rel = os.path.relpath(dirpath, CGROOT)
                        out["" if rel == "." else rel] = int(field[7:])
                break
    return out


def parent_of(path: str) -> str:
    return path.rpartition("/")[0]


def deltas(prev: dict[str, int], cur: dict[str, int]) -> dict[str, int]:
    """Per-leaf write deltas, with exited children and kernel writes as residuals."""
    d: dict[str, int] = {}
    for path, val in cur.items():
        # A cgroup absent last time was created since: it started at zero.
        d[path] = max(0, val - prev.get(path, 0))
    children: dict[str, list[str]] = {}
    for path in cur:
        if path:
            children.setdefault(parent_of(path), []).append(path)
    out: dict[str, int] = {}
    for path, delta in d.items():
        kids = children.get(path)
        if not kids:
            out[path] = delta
            continue
        residual = delta - sum(d[k] for k in kids)
        label = "(kernel)" if path == "" else f"{path}/(exited)"
        out[label] = residual
    return {k: v for k, v in out.items() if v >= MIN_DELTA}


def short(path: str) -> str:
    if path.startswith(USER_PREFIX):
        return "user:" + path[len(USER_PREFIX):]
    return path


def append_line(record: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    try:
        if LOG.stat().st_size >= ROTATE_BYTES:
            LOG.replace(LOG.with_suffix(".jsonl.1"))
    except FileNotFoundError:
        pass
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, separators=(",", ":")) + "\n")


def daemon() -> int:
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        os.nice(10)
    except OSError:
        pass
    dev = root_fs_device()
    prev = sample(dev)
    while True:
        # Sleep to the next whole minute so lines line up with wall-clock minutes.
        time.sleep(INTERVAL_S - time.time() % INTERVAL_S)
        cur = sample(dev)
        total = max(0, cur.get("", 0) - prev.get("", 0))
        top = deltas(prev, cur)
        prev = cur
        if total < MIN_DELTA and not top:
            continue
        append_line({
            "t": int(time.time()),
            "total": total,
            "cg": {short(k): v for k, v in sorted(top.items(), key=lambda kv: -kv[1])},
        })


def read_log(since: float) -> list[dict]:
    records: list[dict] = []
    for path in (LOG.with_suffix(".jsonl.1"), LOG):
        try:
            with path.open(encoding="utf-8") as f:
                for line in f:
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if rec.get("t", 0) >= since:
                        records.append(rec)
        except FileNotFoundError:
            continue
    return records


def mb(n: float) -> str:
    return f"{n / 1e6:,.0f} MB" if n >= 1e7 else f"{n / 1e6:,.1f} MB"


def print_table(per_cg: dict[str, int], total: int, seconds: float, header: str) -> None:
    print(header)
    print(f"  all writes to /: {mb(total)}  ({total / 1e6 / max(seconds, 1):.1f} MB/s average)")
    if not per_cg:
        print("  no cgroup wrote 1 MB or more")
    for name, n in sorted(per_cg.items(), key=lambda kv: -kv[1])[:15]:
        print(f"  {mb(n):>10}  {n / 1e6 / max(seconds, 1):6.1f} MB/s  {name}")
    try:
        print("  io pressure now:", Path("/proc/pressure/io").read_text().splitlines()[0])
    except OSError:
        pass


def report(minutes: float) -> int:
    since = time.time() - minutes * 60
    records = read_log(since)
    per_cg: dict[str, int] = {}
    total = 0
    for rec in records:
        total += rec.get("total", 0)
        for name, n in rec.get("cg", {}).items():
            per_cg[name] = per_cg.get(name, 0) + n
    if not records and not LOG.exists():
        print(f"no log at {LOG}; is disk-writes.service running? (systemctl --user status disk-writes)")
        return 1
    print_table(per_cg, total, minutes * 60,
                f"disk writes in the last {minutes:g} min ({len(records)} busy minutes logged, quiet minutes skipped):")
    return 0


def live(seconds: float) -> int:
    dev = root_fs_device()
    prev = sample(dev)
    time.sleep(seconds)
    cur = sample(dev)
    top = deltas(prev, cur)
    print_table({short(k): v for k, v in top.items()}, max(0, cur.get("", 0) - prev.get("", 0)),
                seconds, f"disk writes in the last {seconds:g} s (live sample):")
    return 0


def main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else "report"
    arg = float(argv[2]) if len(argv) > 2 else None
    if cmd == "daemon":
        return daemon()
    if cmd == "report":
        return report(arg or 10)
    if cmd == "live":
        return live(arg or 10)
    try:  # `disk-writes 30` means report 30
        return report(float(cmd))
    except ValueError:
        print(__doc__.strip().split("\n\n")[1])
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
