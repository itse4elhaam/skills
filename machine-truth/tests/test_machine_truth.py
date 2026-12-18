"""machine-truth against a fake cgroup tree, fake /proc and fake colab-gate state. Nothing live is read.
Run: python3 -m unittest discover -s machine-truth/tests"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
MT = HERE.parent / "scripts" / "machine-truth"
UID = os.getuid()


def stat_line(pid: int, comm: str, state: str, ticks: int, start: int) -> str:
    # fields after ")": state(3) ... utime(14) stime(15) ... starttime(22)
    rest = [state] + ["0"] * 10 + [str(ticks), "0"] + ["0"] * 6 + [str(start)] + ["0"] * 5
    return f"{pid} ({comm}) " + " ".join(rest) + "\n"


class MachineTruthTest(unittest.TestCase):
    def setUp(self) -> None:
        t = Path(tempfile.mkdtemp(prefix="machine-truth-test-"))
        self.t, self.proc, self.cg = t, t / "proc", t / "cgroup"
        (self.proc).mkdir()
        (self.proc / "uptime").write_text("10000.0 0\n")
        self.app = f"user.slice/user-{UID}.slice/user@{UID}.service/app.slice"
        self.gate = t / "gate.json"
        self.gate.write_text(json.dumps({
            "leases": {"L17": {"session": "gate-l4-16", "job": "ep1-shorts-g4", "accel": "L4", "pid": None}},
            "runtimes": {"gate-l4-16": {"accel": "L4", "state": "leased", "lease": "L17"}}}))
        self.env = dict(os.environ, MACHINE_TRUTH_PROC=str(self.proc), MACHINE_TRUTH_CGROUP=str(self.cg),
                        MACHINE_TRUTH_STATE_DIR=str(t / "state"), MACHINE_TRUTH_GATE_STATE=str(self.gate))

    def scope(self, name: str, frozen: bool, usage: int, pids: list[int]) -> str:
        d = self.cg / self.app / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "cgroup.events").write_text(f"populated 1\nfrozen {int(frozen)}\n")
        (d / "cpu.stat").write_text(f"usage_usec {usage}\nuser_usec 0\n")
        (d / "cgroup.procs").write_text("".join(f"{p}\n" for p in pids))
        return f"/{self.app}/{name}"

    def proc_(self, pid: int, cmd: str, cg: str, state: str = "S", ticks: int = 0, start: int = 100, env: str = "") -> None:
        d = self.proc / str(pid)
        d.mkdir(exist_ok=True)
        (d / "stat").write_text(stat_line(pid, cmd.split()[0].rsplit("/", 1)[-1][:15], state, ticks, start))
        (d / "cmdline").write_bytes(cmd.replace(" ", "\0").encode() + b"\0")
        (d / "cgroup").write_text(f"0::{cg}\n")
        (d / "environ").write_bytes(env.encode())

    def history(self, samples: list[dict]) -> None:
        (self.t / "state").mkdir(exist_ok=True)
        (self.t / "state" / "samples.json").write_text(json.dumps(samples))

    def run_mt(self, *args: str) -> dict:
        r = subprocess.run([sys.executable, str(MT), "--json", "--live-seconds", "0", *args], env=self.env,
                           text=True, capture_output=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_frozen_scope_is_frozen_even_though_ps_says_sleeping(self) -> None:
        cg = self.scope("capped-heavy-1.scope", True, 5_000_000, [301])
        self.proc_(301, "python3 scripts/vstore.py render --project x", cg, state="S", ticks=500)
        now = time.time()
        self.history([{"ts": now - 60, "pids": {"301": [500, 100]}, "cgroups": {cg: 5_000_000}},
                      {"ts": now - 300, "pids": {"301": [500, 100]}, "cgroups": {cg: 5_000_000}}])
        rep = self.run_mt()
        it = next(i for i in rep["items"] if i["kind"] == "scope")
        self.assertEqual(it["state"], "FROZEN")
        self.assertTrue(it["frozen"])
        self.assertEqual(it["cpu_1m"], 0.0)
        self.assertEqual(it["slice"], "app.slice")

    def test_running_render_cpu_from_counters_and_lease_granted_accel(self) -> None:
        cg = f"/{self.app}/tmux.scope"
        (self.cg / self.app / "tmux.scope").mkdir(parents=True)
        (self.cg / self.app / "tmux.scope" / "cgroup.events").write_text("populated 1\nfrozen 0\n")
        # 3000 ticks = 30 cpu-seconds over 60 s = 50% of a core
        self.proc_(401, "ffmpeg -i in.mp4 out.mp4", cg, state="R", ticks=3000, env="COLAB_SESSION=gate-l4-16\0")
        now = time.time()
        self.history([{"ts": now - 300, "pids": {"401": [0, 100]}, "cgroups": {}},
                      {"ts": now - 60, "pids": {"401": [0, 100]}, "cgroups": {}}])
        rep = self.run_mt()
        it = next(i for i in rep["items"] if i.get("pid") == "401")
        self.assertEqual(it["state"], "RUNNING")
        self.assertAlmostEqual(it["cpu_1m"], 50, delta=3)
        self.assertAlmostEqual(it["cpu_5m"], 10, delta=1)
        self.assertEqual(it["lease"]["granted"], "L4")
        self.assertEqual(it["lease"]["lease"], "L17")
        self.assertEqual(it["lease"]["label"], "ep1-shorts@L4", "the label shows the granted GPU, not the requested one")

    def test_old_render_with_no_cpu_is_idle_not_busy(self) -> None:
        cg = f"/{self.app}/x.scope"
        self.proc_(501, "node node_modules/.bin/remotion render", cg, ticks=900, start=100)
        now = time.time()
        self.history([{"ts": now - 60, "pids": {"501": [900, 100]}, "cgroups": {}}])
        it = next(i for i in self.run_mt()["items"] if i.get("pid") == "501")
        self.assertEqual(it["state"], "IDLE")
        self.assertGreater(it["wall_age_s"], 9000, "age is reported, but it does not make it busy")

    def test_stopped_process_and_pid_reuse(self) -> None:
        cg = f"/{self.app}/y.scope"
        self.proc_(601, "blender -b scene.blend", cg, state="T", ticks=10, start=200)
        now = time.time()
        self.history([{"ts": now - 60, "pids": {"601": [0, 999]}, "cgroups": {}}])  # different starttime
        it = next(i for i in self.run_mt()["items"] if i.get("pid") == "601")
        self.assertEqual(it["state"], "STOPPED")
        self.assertIsNone(it["cpu_1m"], "a reused PID gives no CPU figure rather than a wrong one")

    def test_no_history_says_unknown_never_guesses(self) -> None:
        self.proc_(701, "ffmpeg -i a b", f"/{self.app}/z.scope", ticks=10)
        it = next(i for i in self.run_mt()["items"] if i.get("pid") == "701")
        self.assertEqual(it["state"], "UNKNOWN")
        self.assertIsNone(it["cpu_1m"])

    def test_sample_subcommand_records_history(self) -> None:
        self.proc_(801, "sleep 100", f"/{self.app}/z.scope")
        r = subprocess.run([sys.executable, str(MT), "sample"], env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        hist = json.loads((self.t / "state" / "samples.json").read_text())
        self.assertIn("801", hist[-1]["pids"])


if __name__ == "__main__":
    unittest.main()
