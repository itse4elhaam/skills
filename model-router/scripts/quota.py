"""Read usage only. Never start a session, refresh credentials or run guard checks."""
import json
import os
import runpy
import subprocess
import time
from datetime import datetime, timedelta
from pathlib import Path

HOME = Path.home()


def timestamp(value):
    if isinstance(value, str):
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    return float(value)


def minimum(windows, now):
    values = []
    for remaining, reset in windows:
        if reset and timestamp(reset) <= now:
            continue
        if not 0 <= remaining <= 100:
            raise ValueError("invalid percentage")
        values.append(remaining)
    return min(values) if values else None


def codex(now):
    root = Path(os.environ.get("CODEX_HOME") or HOME / ".codex") / "sessions"
    day = datetime.fromtimestamp(now)
    folders = [root / (day - timedelta(days=i)).strftime("%Y/%m/%d") for i in (0, 1)]
    files = [p for folder in folders for p in folder.glob("*.jsonl")]
    latest, result = now - 900, None
    for path in sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)[:10]:
        size = path.stat().st_size
        with path.open("rb") as f:
            f.seek(max(0, size - 1024 * 1024))
            if f.tell():
                f.readline()
            for line in reversed(f.readlines()):
                if b'"rate_limits"' not in line:
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                payload = event.get("payload") or {}
                if payload.get("type") != "token_count":
                    continue
                limits = payload.get("rate_limits") or {}
                if limits.get("limit_id") not in (None, "codex") or not limits:
                    continue
                stamp = timestamp(event["timestamp"])
                if latest < stamp <= now:
                    latest = stamp
                    result = minimum(((100 - w["used_percent"], w.get("resets_at"))
                                      for w in (limits.get("primary"), limits.get("secondary")) if w), now)
                    if limits.get("spend_control_reached"):
                        result = 0
                break
    return result


def gemini(data, now):
    return minimum(((b["remaining_fraction"] * 100, b.get("reset_time"))
                    for group in data["command"]["data"]["groups"]
                    if group["name"].lower() == "gemini models"
                    for b in group["buckets"] if not b.get("disabled")), now)


def antigravity(now):
    output = subprocess.check_output([str(HOME / ".local/bin/agy-usage"), "--json"],
                                     stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                     timeout=35, text=True)
    for line in output.splitlines():
        if line.startswith("{"):
            data = json.loads(line)
            if data.get("status") == "SUCCESS" and not data.get("num_turns"):
                return gemini(data, now)
    return None


def claude_remaining(data, now):
    if data.get("limits"):
        return minimum(((100 - w["percent"], w.get("resets_at")) for w in data["limits"]
                        if not w.get("scope") or "opus" in str(w["scope"]).lower()), now)
    return minimum(((100 - data[key]["utilization"], data[key].get("resets_at"))
                    for key in ("five_hour", "seven_day", "seven_day_opus") if data.get(key)), now)


def claude(now):
    # Reuse only the workstation's read-only fetch function. Never call main/check.
    guard = runpy.run_path(str(HOME / ".local/bin/claude-usage-guard"))
    return claude_remaining(guard["fetch"](), now)


READERS = {"codex": codex, "antigravity": antigravity, "claude": claude}


def read(provider, refresh=False):
    now = time.time()
    cache = HOME / ".cache/model-route" / (provider + ".json")
    if not refresh:
        try:
            data = json.loads(cache.read_text())
            if 0 <= now - data["at"] < 120:
                return data
        except (OSError, ValueError, KeyError, TypeError):
            pass
    try:
        value = READERS[provider](now)
    except Exception:
        # Independent providers can fail. Never surface credentials or raw output.
        value = None
    data = {"at": now, "remaining": value}
    try:
        cache.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        tmp = cache.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(data))
        tmp.replace(cache)
    except OSError:
        pass
    return data
