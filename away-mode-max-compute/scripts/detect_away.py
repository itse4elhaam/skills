#!/usr/bin/env python3
"""Read-only away-mode detector for Elhaam's Ubuntu GNOME workstation.

Checks screen lock, display power, Mutter input idle time, local mic/dictation
activity, Nightwatch awake state, thermals, disk headroom, and AC/battery state.
Never modifies desktop, audio, power, or accessibility settings.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from typing import Any, Callable

# Nightwatch soft thermal ceilings (degrees Celsius).
SOFT_CPU_C = 88.0
SOFT_NVME_COMP_C = 63.0
SOFT_NVME_CTRL_C = 85.0

# Reserve at least 10 GiB free on root filesystem.
MIN_DISK_FREE_GIB = 10.0

# Pause max-compute on battery at or below this percentage.
LOW_BATTERY_PCT = 20.0

# Default presence thresholds (seconds) for the progressive away-mode curve.
TIER_RAMP_70_IDLE_S = 900.0   # 15 min -> 70% CPU
TIER_RAMP_85_IDLE_S = 1200.0  # 20 min -> 85% CPU
TIER_MAX_100_IDLE_S = 1500.0  # 25 min -> 100% CPU
DEFAULT_IDLE_THRESHOLD_S = TIER_RAMP_70_IDLE_S
DEFAULT_NIGHTWATCH_IDLE_S = 60.0
DEFAULT_DICTATION_WINDOW_S = 90.0

CommandRunner = Callable[[list[str], dict[str, str] | None, float], tuple[int, str, str]]


def default_run_cmd(
    cmd: list[str],
    env: dict[str, str] | None = None,
    timeout: float = 2.0,
) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            cmd,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, "", str(exc)


def _session_env(base_env: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ if base_env is None else base_env)
    uid = os.getuid()
    runtime_dir = env.get("XDG_RUNTIME_DIR") or f"/run/user/{uid}"
    if not env.get("DBUS_SESSION_BUS_ADDRESS"):
        bus_path = f"{runtime_dir}/bus"
        if os.path.exists(bus_path):
            env["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={bus_path}"
    return env


def probe_gnome_screensaver(
    run_cmd: CommandRunner = default_run_cmd,
    env: dict[str, str] | None = None,
) -> bool | None:
    rc, out, _ = run_cmd(
        [
            "gdbus",
            "call",
            "--session",
            "--dest",
            "org.gnome.ScreenSaver",
            "--object-path",
            "/org/gnome/ScreenSaver",
            "--method",
            "org.gnome.ScreenSaver.GetActive",
        ],
        env,
        2.0,
    )
    if rc != 0:
        return None
    if "(true,)" in out:
        return True
    if "(false,)" in out:
        return False
    return None


def probe_loginctl_session(
    uid: int | None = None,
    run_cmd: CommandRunner = default_run_cmd,
) -> dict[str, Any]:
    target_uid = os.getuid() if uid is None else uid
    rc, out, _ = run_cmd(["loginctl", "list-sessions", "--no-legend"], None, 2.0)
    if rc != 0 or not out:
        return {"session_id": None, "locked": None, "idle_hint": None}

    candidate_ids: list[str] = []
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1] == str(target_uid):
            candidate_ids.append(parts[0])

    best: dict[str, Any] | None = None
    for sid in candidate_ids:
        rc2, props_out, _ = run_cmd(
            [
                "loginctl",
                "show-session",
                sid,
                "-p",
                "Type",
                "-p",
                "Class",
                "-p",
                "Remote",
                "-p",
                "Active",
                "-p",
                "State",
                "-p",
                "LockedHint",
                "-p",
                "IdleHint",
            ],
            None,
            2.0,
        )
        if rc2 != 0:
            continue
        props: dict[str, str] = {}
        for line in props_out.splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                props[k.strip()] = v.strip()
        if props.get("Class") != "user" or props.get("Remote") == "yes":
            continue
        is_graphical = props.get("Type") in ("x11", "wayland")
        is_active = props.get("Active") == "yes" or props.get("State") == "active"
        score = (2 if is_graphical else 0) + (1 if is_active else 0)
        entry = {
            "score": score,
            "session_id": sid,
            "type": props.get("Type"),
            "active": is_active,
            "locked": (
                True
                if props.get("LockedHint") == "yes"
                else False
                if props.get("LockedHint") == "no"
                else None
            ),
            "idle_hint": (
                True
                if props.get("IdleHint") == "yes"
                else False
                if props.get("IdleHint") == "no"
                else None
            ),
        }
        if best is None or entry["score"] > best["score"]:
            best = entry

    if best is None:
        return {"session_id": None, "locked": None, "idle_hint": None}
    best.pop("score", None)
    return best


def probe_mutter_idle_seconds(
    run_cmd: CommandRunner = default_run_cmd,
    env: dict[str, str] | None = None,
) -> float | None:
    rc, out, _ = run_cmd(
        [
            "gdbus",
            "call",
            "--session",
            "--dest",
            "org.gnome.Mutter.IdleMonitor",
            "--object-path",
            "/org/gnome/Mutter/IdleMonitor/Core",
            "--method",
            "org.gnome.Mutter.IdleMonitor.GetIdletime",
        ],
        env,
        2.0,
    )
    if rc != 0:
        return None
    match = re.search(r"\b(\d+)\b", out)
    if not match:
        return None
    return round(int(match.group(1)) / 1000.0, 2)


def probe_display_power(
    run_cmd: CommandRunner = default_run_cmd,
    env: dict[str, str] | None = None,
    sysfs_root: str = "/sys",
    proc_root: str = "/proc",
) -> dict[str, Any]:
    # 1. Mutter DisplayConfig PowerSaveMode: 0=On, 1=Standby, 2=Suspend, 3=Off.
    mutter_mode: int | None = None
    rc, out, _ = run_cmd(
        [
            "gdbus",
            "call",
            "--session",
            "--dest",
            "org.gnome.Mutter.DisplayConfig",
            "--object-path",
            "/org/gnome/Mutter/DisplayConfig",
            "--method",
            "org.freedesktop.DBus.Properties.Get",
            "org.gnome.Mutter.DisplayConfig",
            "PowerSaveMode",
        ],
        env,
        2.0,
    )
    if rc == 0:
        match = re.search(r"<(-?\d+)>", out)
        if match:
            mutter_mode = int(match.group(1))

    # 2. Connected DRM connector DPMS states.
    drm_states: dict[str, str] = {}
    for status_path in sorted(glob.glob(f"{sysfs_root}/class/drm/card*-*/status")):
        try:
            status = Path(status_path).read_text().strip()
        except OSError:
            continue
        if status != "connected":
            continue
        conn_dir = Path(status_path).parent
        dpms_path = conn_dir / "dpms"
        try:
            dpms = dpms_path.read_text().strip()
        except OSError:
            dpms = "unknown"
        drm_states[conn_dir.name] = dpms

    drm_any_on = any(state.lower() == "on" for state in drm_states.values())
    drm_all_off = bool(drm_states) and all(
        state.lower() in ("off", "standby", "suspend") for state in drm_states.values()
    )

    # 3. Internal backlight panel state.
    backlight_off: bool | None = None
    actual_brightness: int | None = None
    bl_power: int | None = None
    for bl_dir in sorted(glob.glob(f"{sysfs_root}/class/backlight/*")):
        b_dir = Path(bl_dir)
        try:
            actual_brightness = int((b_dir / "actual_brightness").read_text().strip())
        except (OSError, ValueError):
            actual_brightness = None
        try:
            bl_power = int((b_dir / "bl_power").read_text().strip())
        except (OSError, ValueError):
            bl_power = None
        if actual_brightness is not None or bl_power is not None:
            backlight_off = (actual_brightness == 0) or (bl_power is not None and bl_power != 0)
            break

    # 4. Lid state.
    lid_state: str | None = None
    for lid_path in sorted(glob.glob(f"{proc_root}/acpi/button/lid/*/state")):
        try:
            text = Path(lid_path).read_text().strip().lower()
        except OSError:
            continue
        if "closed" in text:
            lid_state = "closed"
            break
        if "open" in text:
            lid_state = "open"
            break

    # Combine display power signals.
    # If any connected DRM output is On, displays are not all off (even if laptop lid is closed).
    displays_off: bool | None
    if drm_any_on:
        displays_off = False
    elif mutter_mode is not None and mutter_mode > 0:
        displays_off = True
    elif drm_all_off:
        displays_off = True
    elif backlight_off is True and not drm_states:
        displays_off = True
    elif mutter_mode == 0 or backlight_off is False:
        displays_off = False
    else:
        displays_off = None

    return {
        "displays_off": displays_off,
        "mutter_power_save_mode": mutter_mode,
        "drm_connected_dpms": drm_states,
        "backlight_actual": actual_brightness,
        "backlight_power": bl_power,
        "lid_state": lid_state,
    }


def probe_local_audio_dictation(
    run_cmd: CommandRunner = default_run_cmd,
    history_path: Path | None = None,
    now: float | None = None,
    dictation_window_s: float = DEFAULT_DICTATION_WINDOW_S,
) -> dict[str, Any]:
    now_ts = time.time() if now is None else now
    mic_active: bool | None = None

    rc_out, source_outputs, _ = run_cmd(["pactl", "list", "short", "source-outputs"], None, 2.0)
    rc_src, sources, _ = run_cmd(["pactl", "list", "short", "sources"], None, 2.0)

    if rc_out == 0 or rc_src == 0:
        active_outputs = bool(source_outputs.strip()) if rc_out == 0 else False
        running_mic_source = False
        if rc_src == 0:
            for line in sources.splitlines():
                parts = line.split()
                if len(parts) >= 2:
                    name = parts[1]
                    state = parts[-1].upper()
                    if not name.endswith(".monitor") and state == "RUNNING":
                        running_mic_source = True
                        break
        mic_active = active_outputs or running_mic_source

    if history_path is None:
        data_home = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local/share"))
        history_path = data_home / "desktop-dictation" / "history.json"

    dictation_age_s: float | None = None
    local_dictation_recent = False
    try:
        mtime = history_path.stat().st_mtime
        dictation_age_s = round(max(0.0, now_ts - mtime), 1)
        local_dictation_recent = dictation_age_s <= dictation_window_s
    except OSError:
        pass

    return {
        "mic_active": mic_active,
        "dictation_age_seconds": dictation_age_s,
        "local_dictation_recent": local_dictation_recent,
    }


def probe_nightwatch(
    state_paths: list[Path] | None = None,
    pid_alive: Callable[[int], bool] | None = None,
) -> dict[str, Any]:
    if state_paths is None:
        uid = os.getuid()
        candidates: list[Path] = []
        xdg_runtime = os.environ.get("XDG_RUNTIME_DIR")
        if xdg_runtime:
            candidates.append(Path(xdg_runtime) / "nightwatch-awake")
        run_user = Path(f"/run/user/{uid}/nightwatch-awake")
        if run_user not in candidates:
            candidates.append(run_user)
        cache_fallback = Path.home() / ".cache" / "nightwatch-awake"
        if cache_fallback not in candidates:
            candidates.append(cache_fallback)
        state_paths = candidates

    if pid_alive is None:
        def _default_pid_alive(pid: int) -> bool:
            proc_cmdline = Path(f"/proc/{pid}/cmdline")
            if Path("/proc").is_dir():
                try:
                    cmdline = proc_cmdline.read_bytes()
                    return b"nightwatch" in cmdline.lower()
                except OSError:
                    return False
            try:
                os.kill(pid, 0)
                return True
            except OSError:
                return False

        pid_alive = _default_pid_alive

    for path in state_paths:
        if not path.is_file():
            continue
        try:
            raw = path.read_text().strip()
        except OSError:
            continue
        pid: int | None = None
        try:
            pid = int(raw)
        except ValueError:
            pid = None
        alive = pid_alive(pid) if pid is not None else False
        return {
            "active": alive,
            "state_file": str(path),
            "pid": pid,
            "stale": not alive,
        }

    return {"active": False, "state_file": None, "pid": None, "stale": False}


def probe_temperatures(sysfs_root: str = "/sys") -> dict[str, float | None]:
    temps: dict[str, float | None] = {
        "cpu_c": None,
        "nvme_composite_c": None,
        "nvme_ctrl_c": None,
    }
    for hwmon in sorted(glob.glob(f"{sysfs_root}/class/hwmon/hwmon*")):
        h_dir = Path(hwmon)
        try:
            name = (h_dir / "name").read_text().strip()
        except OSError:
            continue
        if name == "coretemp":
            pkg: float | None = None
            for label_path in sorted(glob.glob(str(h_dir / "temp*_label"))):
                try:
                    label = Path(label_path).read_text().strip()
                except OSError:
                    continue
                if label == "Package id 0":
                    input_path = Path(label_path[:-6] + "_input")
                    try:
                        pkg = round(int(input_path.read_text().strip()) / 1000.0, 1)
                    except (OSError, ValueError):
                        pass
                    break
            if pkg is None:
                try:
                    pkg = round(int((h_dir / "temp1_input").read_text().strip()) / 1000.0, 1)
                except (OSError, ValueError):
                    pass
            if pkg is not None:
                temps["cpu_c"] = pkg
        elif name == "nvme":
            for label_path in sorted(glob.glob(str(h_dir / "temp*_label"))):
                try:
                    label = Path(label_path).read_text().strip()
                    val = round(int(Path(label_path[:-6] + "_input").read_text().strip()) / 1000.0, 1)
                except (OSError, ValueError):
                    continue
                if label == "Composite":
                    temps["nvme_composite_c"] = val
                elif label == "Sensor 2":
                    temps["nvme_ctrl_c"] = val
            if temps["nvme_composite_c"] is None:
                try:
                    temps["nvme_composite_c"] = round(
                        int((h_dir / "temp1_input").read_text().strip()) / 1000.0, 1
                    )
                except (OSError, ValueError):
                    pass
    return temps


def probe_power(sysfs_root: str = "/sys") -> dict[str, Any]:
    ac_online: bool | None = None
    battery_pct: float | None = None
    battery_status: str | None = None
    for ps_dir in sorted(glob.glob(f"{sysfs_root}/class/power_supply/*")):
        p = Path(ps_dir)
        try:
            ps_type = (p / "type").read_text().strip()
        except OSError:
            continue
        if ps_type == "Mains":
            try:
                ac_online = (p / "online").read_text().strip() == "1"
            except OSError:
                pass
        elif ps_type == "Battery" and battery_pct is None:
            try:
                battery_pct = float((p / "capacity").read_text().strip())
            except (OSError, ValueError):
                pass
            try:
                battery_status = (p / "status").read_text().strip()
            except OSError:
                pass
    return {
        "ac_online": ac_online,
        "battery_pct": battery_pct,
        "battery_status": battery_status,
    }


def probe_memory(proc_meminfo: str = "/proc/meminfo") -> dict[str, Any]:
    total_kb = 0
    avail_kb = 0
    try:
        for line in Path(proc_meminfo).read_text().splitlines():
            if line.startswith("MemTotal:"):
                total_kb = int(line.split()[1])
            elif line.startswith("MemAvailable:"):
                avail_kb = int(line.split()[1])
    except (OSError, ValueError):
        return {"ram_total_gib": None, "ram_available_gib": None, "ram_used_pct": None}
    if total_kb <= 0:
        return {"ram_total_gib": None, "ram_available_gib": None, "ram_used_pct": None}
    used_kb = max(0, total_kb - avail_kb)
    return {
        "ram_total_gib": round(total_kb / (1024.0 * 1024.0), 1),
        "ram_available_gib": round(avail_kb / (1024.0 * 1024.0), 1),
        "ram_used_pct": round(used_kb * 100.0 / total_kb, 1),
    }


def probe_disk(path: str = "/") -> dict[str, Any]:
    try:
        usage = shutil.disk_usage(path)
        free_gib = round(usage.free / (1024.0 ** 3), 1)
        return {"disk_free_gib": free_gib, "disk_ok": free_gib >= MIN_DISK_FREE_GIB}
    except OSError:
        return {"disk_free_gib": None, "disk_ok": True}


def evaluate_away_state(
    *,
    screensaver_locked: bool | None,
    loginctl_locked: bool | None,
    displays_off: bool | None,
    idle_seconds: float | None,
    mic_active: bool | None,
    local_dictation_recent: bool,
    nightwatch_awake: bool,
    temps: dict[str, float | None],
    power: dict[str, Any],
    disk: dict[str, Any],
    cpu_count: int,
    colab_cli_available: bool,
    idle_threshold_s: float = DEFAULT_IDLE_THRESHOLD_S,
    nightwatch_idle_s: float = DEFAULT_NIGHTWATCH_IDLE_S,
    ramp_85_idle_s: float = TIER_RAMP_85_IDLE_S,
    max_100_idle_s: float = TIER_MAX_100_IDLE_S,
) -> dict[str, Any]:
    if screensaver_locked is True or loginctl_locked is True:
        screen_locked: bool | None = True
    elif screensaver_locked is False or loginctl_locked is False:
        screen_locked = False
    else:
        screen_locked = None

    away_reasons: list[str] = []
    desk_reasons: list[str] = []

    # Determine presence mode and progressive tier:
    # - Screen locked (immediately) -> max_100 (100% CPU)
    # - Unlocked + mic/dictation active (within 90s) -> capped_60 (60% CPU)
    # - Unlocked idle >= 25m (1500s+) -> max_100 (100% CPU)
    # - Unlocked idle 20m..25m (1200s..1500s) -> ramp_85 (85% CPU)
    # - Unlocked idle 15m..20m (900s..1200s) -> ramp_70 (70% CPU)
    # - Unlocked idle < 15m (<900s) -> capped_60 (60% CPU)
    # - Probes unreadable -> fail-safe to capped_60 (60% CPU)
    away = False
    confidence = "high"
    base_tier = "capped_60"

    if screen_locked is True:
        away = True
        base_tier = "max_100"
        away_reasons.append("screen_locked")
    elif screen_locked is not True and (mic_active is True or local_dictation_recent):
        away = False
        base_tier = "capped_60"
        if mic_active is True:
            desk_reasons.append("mic_active")
        if local_dictation_recent:
            desk_reasons.append("local_dictation_recent")
    elif idle_seconds is not None and idle_seconds >= max_100_idle_s:
        away = True
        base_tier = "max_100"
        away_reasons.append(f"idle={int(idle_seconds)}s>={int(max_100_idle_s)}s")
    elif idle_seconds is not None and idle_seconds >= ramp_85_idle_s:
        away = True
        base_tier = "ramp_85"
        away_reasons.append(f"idle={int(idle_seconds)}s>={int(ramp_85_idle_s)}s")
    elif idle_seconds is not None and idle_seconds >= idle_threshold_s:
        away = True
        base_tier = "ramp_70"
        away_reasons.append(f"idle={int(idle_seconds)}s>={int(idle_threshold_s)}s")
    elif screen_locked is False or idle_seconds is not None:
        away = False
        base_tier = "capped_60"
        if screen_locked is False:
            desk_reasons.append("screen_unlocked")
        if displays_off is False:
            desk_reasons.append("display_on")
        if idle_seconds is not None:
            desk_reasons.append(f"idle={int(idle_seconds)}s<{int(idle_threshold_s)}s")
    else:
        # Fail safe to the conservative at-desk caps if presence probes could not be read.
        away = False
        confidence = "low"
        base_tier = "capped_60"
        desk_reasons.append("presence_probes_unavailable")

    if away:
        if displays_off is True:
            away_reasons.append("displays_off")
        if nightwatch_awake:
            away_reasons.append("nightwatch_awake")

    # Evaluate hardware guardrails.
    guardrail_blocks: list[str] = []
    cpu_c = temps.get("cpu_c")
    nvme_comp_c = temps.get("nvme_composite_c")
    nvme_ctrl_c = temps.get("nvme_ctrl_c")

    if cpu_c is not None and cpu_c >= SOFT_CPU_C:
        guardrail_blocks.append(f"cpu_temp={cpu_c:.1f}C>={SOFT_CPU_C:.0f}C")
    if nvme_comp_c is not None and nvme_comp_c >= SOFT_NVME_COMP_C:
        guardrail_blocks.append(f"nvme_temp={nvme_comp_c:.1f}C>={SOFT_NVME_COMP_C:.0f}C")
    if nvme_ctrl_c is not None and nvme_ctrl_c >= SOFT_NVME_CTRL_C:
        guardrail_blocks.append(f"nvme_ctrl_temp={nvme_ctrl_c:.1f}C>={SOFT_NVME_CTRL_C:.0f}C")

    if disk.get("disk_ok") is False:
        guardrail_blocks.append(f"disk_free={disk.get('disk_free_gib')}GiB<{MIN_DISK_FREE_GIB:.0f}GiB")

    ac_online = power.get("ac_online")
    battery_pct = power.get("battery_pct")
    if ac_online is False and battery_pct is not None and battery_pct <= LOW_BATTERY_PCT:
        guardrail_blocks.append(f"low_battery={battery_pct:.0f}%<={LOW_BATTERY_PCT:.0f}%")

    if away and guardrail_blocks:
        tier = "throttled_away"
        recommended_mode = "throttled_away"
        cpu_pct_budget = 50
        recommended_ram_pct = 70
        max_compute_allowed = False
    elif base_tier == "max_100":
        tier = "max_100"
        recommended_mode = "max_compute"
        cpu_pct_budget = 100
        recommended_ram_pct = 85
        max_compute_allowed = True
    elif base_tier == "ramp_85":
        tier = "ramp_85"
        recommended_mode = "ramp_85"
        cpu_pct_budget = 85
        recommended_ram_pct = 80
        max_compute_allowed = False
    elif base_tier == "ramp_70":
        tier = "ramp_70"
        recommended_mode = "ramp_70"
        cpu_pct_budget = 70
        recommended_ram_pct = 75
        max_compute_allowed = False
    else:
        tier = "capped_60"
        recommended_mode = "capped"
        cpu_pct_budget = 60
        recommended_ram_pct = 70
        max_compute_allowed = False

    recommended_cpus = max(1, (cpu_count * cpu_pct_budget) // 100)

    return {
        "away": away,
        "mode": "away" if away else "at_desk",
        "confidence": confidence,
        "tier": tier,
        "cpu_pct_budget": cpu_pct_budget,
        "recommended_mode": recommended_mode,
        "max_compute_allowed": max_compute_allowed,
        "reasons": away_reasons if away else desk_reasons,
        "guardrail_blocks": guardrail_blocks,
        "recommended_budget": {
            "cpus": recommended_cpus,
            "total_cpus": cpu_count,
            "cpu_pct_budget": cpu_pct_budget,
            "ram_cap_pct": recommended_ram_pct,
            "disk_reserve_gib": MIN_DISK_FREE_GIB,
            "thermal_soft_ceilings_c": {
                "cpu": SOFT_CPU_C,
                "nvme_composite": SOFT_NVME_COMP_C,
                "nvme_ctrl": SOFT_NVME_CTRL_C,
            },
            "colab_cli_available": colab_cli_available,
        },
    }


def collect_report(
    *,
    idle_threshold_s: float = DEFAULT_IDLE_THRESHOLD_S,
    nightwatch_idle_s: float = DEFAULT_NIGHTWATCH_IDLE_S,
    dictation_window_s: float = DEFAULT_DICTATION_WINDOW_S,
    run_cmd: CommandRunner = default_run_cmd,
) -> dict[str, Any]:
    env = _session_env()
    screensaver_locked = probe_gnome_screensaver(run_cmd=run_cmd, env=env)
    loginctl = probe_loginctl_session(run_cmd=run_cmd)
    idle_seconds = probe_mutter_idle_seconds(run_cmd=run_cmd, env=env)
    display = probe_display_power(run_cmd=run_cmd, env=env)
    audio = probe_local_audio_dictation(run_cmd=run_cmd, dictation_window_s=dictation_window_s)
    nightwatch = probe_nightwatch()
    temps = probe_temperatures()
    power = probe_power()
    memory = probe_memory()
    disk = probe_disk("/")
    cpu_count = os.cpu_count() or 1
    colab_cli_available = shutil.which("colab") is not None

    decision = evaluate_away_state(
        screensaver_locked=screensaver_locked,
        loginctl_locked=loginctl.get("locked"),
        displays_off=display.get("displays_off"),
        idle_seconds=idle_seconds,
        mic_active=audio.get("mic_active"),
        local_dictation_recent=audio.get("local_dictation_recent", False),
        nightwatch_awake=nightwatch.get("active", False),
        temps=temps,
        power=power,
        disk=disk,
        cpu_count=cpu_count,
        colab_cli_available=colab_cli_available,
        idle_threshold_s=idle_threshold_s,
        nightwatch_idle_s=nightwatch_idle_s,
    )

    decision["signals"] = {
        "screensaver_locked": screensaver_locked,
        "loginctl": loginctl,
        "idle_seconds": idle_seconds,
        "display": display,
        "audio_dictation": audio,
        "nightwatch": nightwatch,
    }
    decision["system"] = {
        "cpu_count": cpu_count,
        "memory": memory,
        "temps": temps,
        "power": power,
        "disk": disk,
        "colab_cli_available": colab_cli_available,
    }
    return decision


def format_short(report: dict[str, Any]) -> str:
    budget = report["recommended_budget"]
    temps = report["system"]["temps"]
    disk = report["system"]["disk"]
    temp_parts = []
    if temps.get("cpu_c") is not None:
        temp_parts.append(f"CPU:{temps['cpu_c']:.0f}C")
    if temps.get("nvme_composite_c") is not None:
        temp_parts.append(f"NVMe:{temps['nvme_composite_c']:.0f}C")
    temp_str = ",".join(temp_parts) if temp_parts else "n/a"

    reasons = ",".join(report["reasons"]) or "none"
    parts = [
        f"mode={report['mode']}",
        f"tier={report['tier']}",
        f"recommended={report['recommended_mode']}",
        f"cpu_pct={report['cpu_pct_budget']}%",
        f"cpus={budget['cpus']}/{budget['total_cpus']}",
        f"ram_cap={budget['ram_cap_pct']}%",
        f"reasons={reasons}",
        f"temps={temp_str}",
        f"disk_free={disk.get('disk_free_gib')}G",
        f"colab={'yes' if budget['colab_cli_available'] else 'no'}",
    ]
    if report["guardrail_blocks"]:
        parts.append(f"blocks={','.join(report['guardrail_blocks'])}")
    return " ".join(parts)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only detector for away-mode max-compute execution."
    )
    parser.add_argument(
        "--short",
        action="store_true",
        help="Print a single-line status summary instead of JSON.",
    )
    parser.add_argument(
        "--exit-code",
        action="store_true",
        help="Exit 0 only when max-compute mode is allowed, else exit 1.",
    )
    parser.add_argument(
        "--idle-threshold",
        type=float,
        default=DEFAULT_IDLE_THRESHOLD_S,
        help=f"Seconds of local input idle time to treat as away (default: {int(DEFAULT_IDLE_THRESHOLD_S)}).",
    )
    parser.add_argument(
        "--dictation-window",
        type=float,
        default=DEFAULT_DICTATION_WINDOW_S,
        help=f"Seconds after local dictation paste to treat user as at desk (default: {int(DEFAULT_DICTATION_WINDOW_S)}).",
    )
    args = parser.parse_args(argv)

    report = collect_report(
        idle_threshold_s=args.idle_threshold,
        dictation_window_s=args.dictation_window,
    )

    if args.short:
        print(format_short(report))
    else:
        print(json.dumps(report, indent=2))

    if args.exit_code:
        return 0 if report["max_compute_allowed"] else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
