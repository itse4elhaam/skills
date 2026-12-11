#!/usr/bin/env python3
"""Unit tests for detect_away.py using mocked probes and temporary sysfs fixtures."""

from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import detect_away as da


def _base_inputs(**overrides):
    data = {
        "screensaver_locked": False,
        "loginctl_locked": False,
        "displays_off": False,
        "idle_seconds": 15.0,
        "mic_active": False,
        "local_dictation_recent": False,
        "nightwatch_awake": False,
        "temps": {"cpu_c": 52.0, "nvme_composite_c": 38.0, "nvme_ctrl_c": 44.0},
        "power": {"ac_online": True, "battery_pct": 100.0, "battery_status": "Not charging"},
        "disk": {"disk_free_gib": 39.0, "disk_ok": True},
        "cpu_count": 20,
        "colab_cli_available": True,
    }
    data.update(overrides)
    return data


class EvaluateAwayStateTests(unittest.TestCase):
    def test_at_desk_unlocked_lit_active(self):
        res = da.evaluate_away_state(**_base_inputs())
        self.assertFalse(res["away"])
        self.assertEqual(res["mode"], "at_desk")
        self.assertEqual(res["tier"], "capped_50")
        self.assertEqual(res["cpu_pct_budget"], 50)
        self.assertEqual(res["recommended_mode"], "capped")
        self.assertFalse(res["max_compute_allowed"])
        self.assertEqual(res["recommended_budget"]["cpus"], 10)
        self.assertEqual(res["recommended_budget"]["ram_cap_pct"], 70)

    def test_screen_locked_activates_max_compute(self):
        res = da.evaluate_away_state(
            **_base_inputs(screensaver_locked=True, loginctl_locked=True, displays_off=True, idle_seconds=300.0)
        )
        self.assertTrue(res["away"])
        self.assertEqual(res["tier"], "max_100")
        self.assertEqual(res["cpu_pct_budget"], 100)
        self.assertEqual(res["recommended_mode"], "max_compute")
        self.assertTrue(res["max_compute_allowed"])
        self.assertEqual(res["recommended_budget"]["cpus"], 20)
        self.assertEqual(res["recommended_budget"]["ram_cap_pct"], 85)
        self.assertIn("screen_locked", res["reasons"])

    def test_progressive_unlocked_idle_tiers(self):
        ramp70 = da.evaluate_away_state(
            **_base_inputs(screensaver_locked=False, displays_off=False, idle_seconds=950.0)
        )
        self.assertTrue(ramp70["away"])
        self.assertEqual(ramp70["tier"], "ramp_70")
        self.assertEqual(ramp70["cpu_pct_budget"], 70)
        self.assertEqual(ramp70["recommended_budget"]["cpus"], 14)

        ramp85 = da.evaluate_away_state(
            **_base_inputs(screensaver_locked=False, displays_off=False, idle_seconds=1250.0)
        )
        self.assertTrue(ramp85["away"])
        self.assertEqual(ramp85["tier"], "ramp_85")
        self.assertEqual(ramp85["cpu_pct_budget"], 85)
        self.assertEqual(ramp85["recommended_budget"]["cpus"], 17)

        max100 = da.evaluate_away_state(
            **_base_inputs(screensaver_locked=False, displays_off=False, idle_seconds=1550.0)
        )
        self.assertTrue(max100["away"])
        self.assertEqual(max100["tier"], "max_100")
        self.assertEqual(max100["cpu_pct_budget"], 100)
        self.assertEqual(max100["recommended_mode"], "max_compute")
        self.assertTrue(max100["max_compute_allowed"])
        self.assertEqual(max100["recommended_budget"]["cpus"], 20)

    def test_active_mic_or_recent_dictation_keeps_at_desk(self):
        res_mic = da.evaluate_away_state(
            **_base_inputs(screensaver_locked=False, idle_seconds=1600.0, mic_active=True)
        )
        self.assertFalse(res_mic["away"])
        self.assertEqual(res_mic["tier"], "capped_50")
        self.assertEqual(res_mic["cpu_pct_budget"], 50)
        self.assertEqual(res_mic["recommended_mode"], "capped")
        self.assertIn("mic_active", res_mic["reasons"])

        res_dict = da.evaluate_away_state(
            **_base_inputs(screensaver_locked=False, idle_seconds=1600.0, local_dictation_recent=True)
        )
        self.assertFalse(res_dict["away"])
        self.assertEqual(res_dict["tier"], "capped_50")
        self.assertEqual(res_dict["cpu_pct_budget"], 50)
        self.assertEqual(res_dict["recommended_mode"], "capped")
        self.assertIn("local_dictation_recent", res_dict["reasons"])

    def test_unlocked_under_15m_stays_capped_even_with_nightwatch_or_displays_off(self):
        still_capped = da.evaluate_away_state(
            **_base_inputs(nightwatch_awake=True, displays_off=True, idle_seconds=180.0)
        )
        self.assertFalse(still_capped["away"])
        self.assertEqual(still_capped["tier"], "capped_50")
        self.assertEqual(still_capped["recommended_mode"], "capped")

    def test_all_probes_unavailable_fails_safe_to_capped(self):
        res = da.evaluate_away_state(
            **_base_inputs(
                screensaver_locked=None,
                loginctl_locked=None,
                displays_off=None,
                idle_seconds=None,
                mic_active=None,
                local_dictation_recent=False,
                nightwatch_awake=False,
            )
        )
        self.assertFalse(res["away"])
        self.assertEqual(res["confidence"], "low")
        self.assertEqual(res["recommended_mode"], "capped")
        self.assertIn("presence_probes_unavailable", res["reasons"])

    def test_guardrails_block_max_compute_when_away(self):
        hot_cpu = da.evaluate_away_state(
            **_base_inputs(
                screensaver_locked=True,
                temps={"cpu_c": 88.0, "nvme_composite_c": 45.0, "nvme_ctrl_c": 50.0},
            )
        )
        self.assertTrue(hot_cpu["away"])
        self.assertFalse(hot_cpu["max_compute_allowed"])
        self.assertEqual(hot_cpu["recommended_mode"], "throttled_away")
        self.assertTrue(any("cpu_temp" in b for b in hot_cpu["guardrail_blocks"]))

        hot_nvme = da.evaluate_away_state(
            **_base_inputs(
                screensaver_locked=True,
                temps={"cpu_c": 60.0, "nvme_composite_c": 63.5, "nvme_ctrl_c": 55.0},
            )
        )
        self.assertEqual(hot_nvme["recommended_mode"], "throttled_away")

        low_disk = da.evaluate_away_state(
            **_base_inputs(
                screensaver_locked=True,
                disk={"disk_free_gib": 8.4, "disk_ok": False},
            )
        )
        self.assertEqual(low_disk["recommended_mode"], "throttled_away")

        low_batt_unplugged = da.evaluate_away_state(
            **_base_inputs(
                screensaver_locked=True,
                power={"ac_online": False, "battery_pct": 18.0, "battery_status": "Discharging"},
            )
        )
        self.assertEqual(low_batt_unplugged["recommended_mode"], "throttled_away")

        low_batt_charging = da.evaluate_away_state(
            **_base_inputs(
                screensaver_locked=True,
                power={"ac_online": True, "battery_pct": 15.0, "battery_status": "Charging"},
            )
        )
        self.assertEqual(low_batt_charging["recommended_mode"], "max_compute")


class ProbeTests(unittest.TestCase):
    def test_probe_gnome_screensaver(self):
        self.assertTrue(da.probe_gnome_screensaver(run_cmd=lambda *_: (0, "(true,)", "")))
        self.assertFalse(da.probe_gnome_screensaver(run_cmd=lambda *_: (0, "(false,)", "")))
        self.assertIsNone(da.probe_gnome_screensaver(run_cmd=lambda *_: (1, "", "err")))

    def test_probe_mutter_idle(self):
        val = da.probe_mutter_idle_seconds(run_cmd=lambda *_: (0, "(uint64 303461,)", ""))
        self.assertEqual(val, 303.46)
        self.assertIsNone(da.probe_mutter_idle_seconds(run_cmd=lambda *_: (1, "", "err")))

    def test_probe_loginctl_prefers_local_graphical_session(self):
        def fake_run(cmd, env, timeout):
            if cmd[:2] == ["loginctl", "list-sessions"]:
                return (0, "10 1000 elhaam seat0 pts/0\n2 1000 elhaam seat0 tty2", "")
            sid = cmd[2]
            if sid == "10":
                return (
                    0,
                    "Type=tty\nClass=user\nRemote=yes\nActive=yes\nState=active\nLockedHint=no\nIdleHint=no",
                    "",
                )
            return (
                0,
                "Type=x11\nClass=user\nRemote=no\nActive=yes\nState=active\nLockedHint=yes\nIdleHint=yes",
                "",
            )

        info = da.probe_loginctl_session(uid=1000, run_cmd=fake_run)
        self.assertEqual(info["session_id"], "2")
        self.assertTrue(info["locked"])
        self.assertTrue(info["idle_hint"])

    def test_probe_display_power_external_monitor_overrides_closed_lid(self):
        with tempfile.TemporaryDirectory() as tmp:
            sysfs = Path(tmp) / "sys"
            proc = Path(tmp) / "proc"
            # Laptop panel off, external DP-1 On.
            edp = sysfs / "class/drm/card1-eDP-1"
            dp1 = sysfs / "class/drm/card1-DP-1"
            bl = sysfs / "class/backlight/intel_backlight"
            lid = proc / "acpi/button/lid/LID0"
            for d in (edp, dp1, bl, lid):
                d.mkdir(parents=True)
            (edp / "status").write_text("connected\n")
            (edp / "dpms").write_text("Off\n")
            (dp1 / "status").write_text("connected\n")
            (dp1 / "dpms").write_text("On\n")
            (bl / "actual_brightness").write_text("0\n")
            (bl / "bl_power").write_text("4\n")
            (lid / "state").write_text("state:      closed\n")

            res = da.probe_display_power(
                run_cmd=lambda *_: (0, "(<0>,)", ""),
                sysfs_root=str(sysfs),
                proc_root=str(proc),
            )
            self.assertFalse(res["displays_off"])
            self.assertEqual(res["lid_state"], "closed")

            # Now turn external DP-1 Off and Mutter PowerSaveMode=3.
            (dp1 / "dpms").write_text("Off\n")
            res_off = da.probe_display_power(
                run_cmd=lambda *_: (0, "(<3>,)", ""),
                sysfs_root=str(sysfs),
                proc_root=str(proc),
            )
            self.assertTrue(res_off["displays_off"])
            self.assertEqual(res_off["mutter_power_save_mode"], 3)

    def test_probe_local_audio_dictation(self):
        with tempfile.TemporaryDirectory() as tmp:
            hist = Path(tmp) / "history.json"
            hist.write_text("[]\n")
            now = time.time()
            # Recent dictation (20s ago) + idle audio.
            os.utime(hist, (now - 20, now - 20))

            def quiet_pactl(cmd, env, timeout):
                if cmd[-1] == "source-outputs":
                    return (0, "", "")
                return (
                    0,
                    "10 alsa_output.monitor PipeWire s16le RUNNING\n11 alsa_input.mic PipeWire s16le SUSPENDED",
                    "",
                )

            res = da.probe_local_audio_dictation(
                run_cmd=quiet_pactl, history_path=hist, now=now, dictation_window_s=90.0
            )
            self.assertFalse(res["mic_active"])
            self.assertTrue(res["local_dictation_recent"])

            # Old dictation (500s ago) + active mic source.
            os.utime(hist, (now - 500, now - 500))

            def active_mic(cmd, env, timeout):
                if cmd[-1] == "source-outputs":
                    return (0, "42 11 99 protocol-native.c s16le", "")
                return (0, "11 alsa_input.mic PipeWire s16le RUNNING", "")

            res2 = da.probe_local_audio_dictation(
                run_cmd=active_mic, history_path=hist, now=now, dictation_window_s=90.0
            )
            self.assertTrue(res2["mic_active"])
            self.assertFalse(res2["local_dictation_recent"])

    def test_probe_nightwatch_live_and_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "nightwatch-awake"
            state.write_text("12345\n")

            live = da.probe_nightwatch(state_paths=[state], pid_alive=lambda pid: pid == 12345)
            self.assertTrue(live["active"])
            self.assertFalse(live["stale"])

            stale = da.probe_nightwatch(state_paths=[state], pid_alive=lambda pid: False)
            self.assertFalse(stale["active"])
            self.assertTrue(stale["stale"])

    def test_probe_temperatures(self):
        with tempfile.TemporaryDirectory() as tmp:
            sysfs = Path(tmp) / "sys"
            ct = sysfs / "class/hwmon/hwmon1"
            nv = sysfs / "class/hwmon/hwmon2"
            ct.mkdir(parents=True)
            nv.mkdir(parents=True)
            (ct / "name").write_text("coretemp\n")
            (ct / "temp1_label").write_text("Package id 0\n")
            (ct / "temp1_input").write_text("61500\n")
            (nv / "name").write_text("nvme\n")
            (nv / "temp1_label").write_text("Composite\n")
            (nv / "temp1_input").write_text("41000\n")
            (nv / "temp2_label").write_text("Sensor 2\n")
            (nv / "temp2_input").write_text("48500\n")

            temps = da.probe_temperatures(sysfs_root=str(sysfs))
            self.assertEqual(temps, {"cpu_c": 61.5, "nvme_composite_c": 41.0, "nvme_ctrl_c": 48.5})


if __name__ == "__main__":
    unittest.main()
