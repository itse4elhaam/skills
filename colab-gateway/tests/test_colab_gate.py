"""End-to-end tests for colab-gate against a fake colab CLI. Run: python3 -m unittest discover colab-gateway/tests"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATE = HERE.parent / "scripts" / "colab-gate"
FAKE = HERE / "fake_colab.py"


class GateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="colab-gate-test-"))
        self.world = self.tmp / "world.json"
        self.sessions = self.tmp / "sessions.json"
        self.sessions.write_text("{}")
        self.cfg = self.tmp / "config.json"
        self.cfg.write_text(json.dumps({
            "poll_s": 0.3, "sessions_cache_s": 0, "usage_cache_s": 0,
            "backoff_412_s": [1, 2], "backoff_503_s": [1, 2], "ticket_ttl_minutes": 1,
            "hold_window": "", "render_patterns": ["NO_RENDER_PATTERN_MATCHES_THIS"],
        }))
        fake = self.tmp / "colab"
        fake.write_text(f"#!/bin/sh\nexec {sys.executable} {FAKE} \"$@\"\n")
        fake.chmod(0o755)
        self.env = dict(os.environ, COLAB_GATE_STATE_DIR=str(self.tmp / "state"), COLAB_GATE_CONFIG=str(self.cfg),
                        COLAB_GATE_COLAB_BIN=str(fake), COLAB_GATE_COLAB_SESSIONS=str(self.sessions),
                        FAKE_COLAB_WORLD=str(self.world))
        for key in ("T3CODE_THREAD_ID", "CODEX_THREAD_ID", "CLAUDE_CODE_SESSION_ID"):
            self.env.pop(key, None)
        self.env["COLAB_GATE_OWNER"] = "thread-a"
        self.set_world(assignments=[], gpu_cap=99, unavailable=[], balance=2000.0, rate=0.0)

    def set_world(self, **kw: object) -> None:
        w = json.loads(self.world.read_text()) if self.world.exists() else {}
        w.update(kw)
        self.world.write_text(json.dumps(w))

    def w(self) -> dict:
        return json.loads(self.world.read_text())

    def gate(self, *args: str, timeout: float = 30) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(GATE), *args], env=self.env, text=True, capture_output=True, timeout=timeout)

    def spawn(self, *args: str) -> subprocess.Popen:
        return subprocess.Popen([sys.executable, str(GATE), *args], env=self.env, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def status(self) -> dict:
        return json.loads(self.gate("status", "--json").stdout)

    # ------------------------------------------------------------------
    def test_fifo_queue_waits_for_foreign_gpu_then_reuses_warm_runtime(self) -> None:
        # Account cap is 1 GPU and a foreign runtime (another thread's L4) holds it.
        self.set_world(gpu_cap=1, assignments=[{"name": "s03ui", "endpoint": "ep-foreign", "accel": "L4"}])
        procs = []
        for job in ("a", "b", "c"):
            procs.append(self.spawn("acquire", "--job", job, "--gpu-order", "G4,L4", "--timeout", "30", "--json"))
            time.sleep(0.4)
        time.sleep(3)
        st = self.status()
        self.assertEqual([q["job"] for q in st["queue"]], ["a", "b", "c"])
        self.assertEqual([q["position"] for q in st["queue"]], [1, 2, 3])
        self.assertTrue(all(q["eta_s"] >= 0 for q in st["queue"]))
        posts = self.w().get("posts", [])
        # Only the head allocates, with backoff: a handful of POSTs, never a storm.
        self.assertLessEqual(len(posts), 6, posts)
        # The foreign runtime is never stopped.
        self.assertFalse(any(c["args"][0] == "stop" for c in self.w()["calls"]))
        # The other thread finishes and frees its L4: job a gets a GPU first.
        self.set_world(assignments=[])
        out_a = json.loads(procs[0].communicate(timeout=20)[0].strip().splitlines()[-1])
        self.assertEqual(out_a["status"], "leased")
        self.assertEqual(out_a["accel"], "G4")
        time.sleep(1.5)
        self.assertIsNone(procs[1].poll(), "b must keep waiting while the cap is 1")
        # a releases: the runtime goes straight to b, no new allocation.
        n_posts = len(self.w()["posts"])
        r = self.gate("release", "--lease", out_a["lease"])
        self.assertEqual(r.returncode, 0, r.stderr)
        out_b = json.loads(procs[1].communicate(timeout=20)[0].strip().splitlines()[-1])
        self.assertEqual(out_b["session"], out_a["session"])
        self.assertEqual(len(self.w()["posts"]), n_posts)
        self.gate("release", "--lease", out_b["lease"])
        out_c = json.loads(procs[2].communicate(timeout=20)[0].strip().splitlines()[-1])
        self.assertEqual(out_c["session"], out_a["session"])
        # Aggressive mode: still held after the last release.
        self.gate("release", "--lease", out_c["lease"])
        st = self.status()
        self.assertEqual([r["state"] for r in st["runtimes"]], ["warm"])
        self.assertFalse(any(c["args"][0] == "stop" for c in self.w()["calls"]))

    def test_503_rotates_to_next_gpu_type(self) -> None:
        self.set_world(unavailable=["G4"])
        r = self.gate("acquire", "--job", "x", "--gpu-order", "G4,L4", "--timeout", "15", "--json")
        out = json.loads(r.stdout)
        self.assertEqual(out["accel"], "L4", r.stderr)

    def test_conservative_mode_stops_idle_l4_on_tick_but_never_on_plain_release(self) -> None:
        self.set_world(balance=450.0)
        out = json.loads(self.gate("acquire", "--job", "x", "--gpu-order", "L4", "--timeout", "15", "--json").stdout)
        self.gate("release", "--lease", out["lease"])
        self.assertEqual(len(self.w()["assignments"]), 1, "a plain release never stops a runtime")
        self.assertEqual(self.status()["mode"], "conservative")
        self.gate("tick", "--force")
        self.assertEqual(self.w()["assignments"], [])

    def test_mode_switch_releases_warm_l4_but_not_foreign(self) -> None:
        out = json.loads(self.gate("acquire", "--job", "x", "--gpu-order", "L4", "--timeout", "15", "--json").stdout)
        self.gate("release", "--lease", out["lease"])
        self.set_world(assignments=self.w()["assignments"] + [{"name": "theirs", "endpoint": "ep-t", "accel": "NONE"}],
                       balance=499.0)
        self.gate("tick", "--force")
        self.assertEqual([a["name"] for a in self.w()["assignments"]], ["theirs"])
        self.assertIn("conservative", self.gate("log", "--grep", "mode_changed").stdout)

    def test_g4_is_never_auto_released_and_stop_needs_user_confirmation(self) -> None:
        self.set_world(balance=450.0)  # even below the CU floor
        out = json.loads(self.gate("acquire", "--job", "x", "--gpu-order", "G4", "--timeout", "15", "--json").stdout)
        r = self.gate("release", "--lease", out["lease"], "--stop")
        self.assertEqual(r.returncode, 3)
        self.assertIn("REFUSED", r.stderr)
        self.assertIn("12.35 CU/h", r.stderr)
        self.assertIn("--user-confirmed", r.stderr)
        self.gate("tick", "--force")
        self.assertEqual(len(self.w()["assignments"]), 1, "G4 must survive conservative mode")
        self.assertIn("g4_held_below_floor", self.gate("log").stdout)
        r = self.gate("release", "-s", out["session"], "--stop", "--user-confirmed")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.w()["assignments"], [])

    def test_stop_refused_while_jobs_queued_or_rendering_or_in_window(self) -> None:
        out = json.loads(self.gate("acquire", "--job", "x", "--gpu-order", "L4", "--timeout", "15", "--json").stdout)
        self.set_world(gpu_cap=1)
        self.gate("acquire", "--job", "next", "--gpu-order", "G4", "--timeout", "0")
        self.gate("acquire", "--job", "next-l4", "--gpu-order", "L4", "--timeout", "0")
        r = self.gate("release", "--lease", out["lease"], "--stop")
        self.assertEqual(r.returncode, 3)
        self.assertIn("queued jobs want it", r.stderr)
        self.assertEqual(len(self.w()["assignments"]), 1)
        # Render activity alone blocks too.
        cfg = json.loads(self.cfg.read_text())
        cfg["render_patterns"] = ["unittest"]
        self.cfg.write_text(json.dumps(cfg))
        for t in self.status()["queue"]:
            self.gate("cancel", "--ticket", t["ticket"])
        r = self.gate("release", "-s", out["session"], "--stop")
        self.assertEqual(r.returncode, 3)
        self.assertIn("render work is running", r.stderr)
        cfg["render_patterns"] = ["NO_MATCH"]
        cfg["hold_window"] = "00:00-23:59"
        self.cfg.write_text(json.dumps(cfg))
        r = self.gate("release", "-s", out["session"], "--stop")
        self.assertEqual(r.returncode, 3)
        self.assertIn("hold window", r.stderr)

    def test_release_of_foreign_runtime_adopts_instead_of_stopping(self) -> None:
        self.set_world(assignments=[{"name": "s03ui", "endpoint": "ep-f", "accel": "L4"}])
        r = self.gate("release", "-s", "s03ui")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(self.w()["assignments"]), 1)
        self.assertEqual(self.status()["runtimes"][0]["origin"], "adopted")

    def test_run_sets_session_env_and_keeps_runtime_warm(self) -> None:
        r = self.gate("run", "--job", "render", "--", sys.executable, "-c",
                      "import os; print(os.environ['COLAB_SESSION'], os.environ['COLAB_GATE_ACCEL'])")
        self.assertEqual(r.returncode, 0, r.stderr)
        session, accel = r.stdout.split()
        self.assertTrue(session.startswith("gate-"))
        st = self.status()
        self.assertEqual(st["runtimes"][0]["state"], "warm")
        self.assertEqual(st["queue"], [])

    def test_ticket_resume_keeps_place_and_no_wait_does_not_jump_queue(self) -> None:
        self.set_world(gpu_cap=0)
        r1 = self.gate("acquire", "--job", "first", "--timeout", "1", "--json")
        self.assertEqual(r1.returncode, 75)
        t1 = json.loads(r1.stdout)["ticket"]
        r2 = self.gate("acquire", "--job", "second", "--timeout", "0", "--json")
        self.assertEqual(json.loads(r2.stdout)["position"], 2)
        r3 = self.gate("acquire", "--job", "opportunist", "--no-wait", "--json")
        self.assertEqual(r3.returncode, 75)
        self.set_world(gpu_cap=99)
        r4 = self.gate("acquire", "--ticket", t1, "--job", "first", "--timeout", "15", "--json")
        self.assertEqual(json.loads(r4.stdout)["status"], "leased", r4.stderr)

    def test_estimate_prefers_gpu_queue_when_faster(self) -> None:
        out = json.loads(self.gate("estimate", "--gpu-minutes", "5", "--local-minutes", "60", "--json").stdout)
        self.assertEqual(out["choice"], "gpu")
        out = json.loads(self.gate("estimate", "--gpu-minutes", "50", "--local-minutes", "10", "--json").stdout)
        self.assertEqual(out["choice"], "local")

    def test_adopt_hands_foreign_runtime_to_queue(self) -> None:
        self.set_world(assignments=[{"name": "old", "endpoint": "ep-old", "accel": "L4"}])
        self.sessions.write_text(json.dumps({"old": {"name": "old", "endpoint": "ep-old", "accelerator": "L4"}}))
        self.assertEqual(self.gate("adopt", "-s", "old").returncode, 0)
        out = json.loads(self.gate("acquire", "--job", "x", "--gpu-order", "L4", "--timeout", "10", "--json").stdout)
        self.assertEqual(out["session"], "old")
        self.assertEqual(self.w().get("posts", []), [])

    def test_release_is_refused_for_another_owners_lease(self) -> None:
        out = json.loads(self.gate("acquire", "--job", "render-a", "--gpu-order", "L4", "--timeout", "15", "--json").stdout)
        self.assertEqual(self.status()["runtimes"][0]["owner"], "thread-a")
        other = dict(self.env, COLAB_GATE_OWNER="thread-b")
        as_b = lambda *a: subprocess.run([sys.executable, str(GATE), *a], env=other, text=True, capture_output=True, timeout=30)
        for args in (["--lease", out["lease"]], ["-s", out["session"]], ["-s", out["session"], "--stop"]):
            r = as_b("release", *args)
            self.assertEqual(r.returncode, 3, args)
            self.assertIn("belongs to another thread", r.stderr)
        self.assertEqual(self.status()["runtimes"][0]["lease"], out["lease"], "lease untouched")
        self.assertEqual(len(self.w()["assignments"]), 1, "nothing stopped")
        self.assertIn("release_not_owner", self.gate("log").stdout)
        # Elhaam's explicit yes lets another thread return it to the pool; the owner always can.
        self.assertEqual(as_b("release", "--lease", out["lease"], "--user-confirmed").returncode, 0)
        out2 = json.loads(self.gate("acquire", "--job", "render-a2", "--gpu-order", "L4", "--timeout", "15", "--json").stdout)
        self.assertEqual(self.gate("release", "--lease", out2["lease"]).returncode, 0)

    def test_legacy_lease_without_owner_can_still_be_returned(self) -> None:
        anon = {k: v for k, v in self.env.items() if k != "COLAB_GATE_OWNER"}
        r = subprocess.run([sys.executable, str(GATE), "acquire", "--job", "old", "--gpu-order", "L4", "--timeout", "15",
                            "--json"], env=anon, text=True, capture_output=True, timeout=30)
        out = json.loads(r.stdout)
        self.assertIsNone(self.status()["runtimes"][0]["owner"])
        self.assertEqual(self.gate("release", "--lease", out["lease"]).returncode, 0)

    def test_bulk_release_is_always_refused(self) -> None:
        self.gate("acquire", "--job", "x", "--gpu-order", "L4", "--timeout", "15", "--json")
        for extra in ([], ["--user-confirmed"], ["--stop", "--user-confirmed"]):
            r = self.gate("release", "--all", *extra)
            self.assertEqual(r.returncode, 3, extra)
            self.assertIn("no bulk release", r.stderr)
        self.assertEqual(len(self.w()["assignments"]), 1)
        self.assertEqual(self.status()["runtimes"][0]["state"], "leased")

    def test_colab_guard_blocks_stop_and_run_and_passes_the_rest(self) -> None:
        guard = HERE.parent / "scripts" / "colab-guard"
        gate_sh = self.tmp / "colab-gate"
        gate_sh.write_text(f"#!/bin/sh\nexec {sys.executable} {GATE} \"$@\"\n")
        gate_sh.chmod(0o755)
        env = dict(self.env, COLAB_GUARD_REAL=self.env["COLAB_GATE_COLAB_BIN"], COLAB_GUARD_GATE=str(gate_sh))
        self.set_world(assignments=[{"name": "s01", "endpoint": "ep-1", "accel": "G4"}])
        run = lambda *a: subprocess.run([str(guard), *a], env=env, text=True, capture_output=True, timeout=30)
        r = run("stop", "-s", "s01")
        self.assertEqual(r.returncode, 3)
        self.assertIn("REFUSED", r.stderr)
        self.assertIn("colab-gate pool", r.stderr)
        self.assertEqual(len(self.w()["assignments"]), 1)
        self.assertEqual(self.status()["runtimes"][0]["session"], "s01")
        self.assertEqual(run("stop", "--all").returncode, 3)
        self.assertEqual(run("--logtostderr", "run", "x.py").returncode, 3)
        self.assertEqual(len(self.w()["assignments"]), 1)
        r = run("sessions")
        self.assertEqual(r.returncode, 0)
        self.assertIn("[s01]", r.stdout)
        self.assertIn("colab_stop_blocked", self.gate("log").stdout)

    def test_idle_runtime_keeps_pings_while_work_runs_then_stops_pings_never_stops_vm(self) -> None:
        cfg = json.loads(self.cfg.read_text())
        cfg.update(idle_grace_minutes=0, idle_grace_in_window_minutes=0, keepalive_minutes=0)
        self.cfg.write_text(json.dumps(cfg))
        a = json.loads(self.gate("acquire", "--job", "a", "--gpu-order", "G4", "--timeout", "15", "--json").stdout)
        b = json.loads(self.gate("acquire", "--job", "b", "--gpu-order", "L4", "--timeout", "15", "--json").stdout)
        self.gate("release", "--lease", a["lease"])
        self.gate("tick")
        execs = [c for c in self.w()["calls"] if c["args"][0] == "exec"]
        self.assertTrue(any(a["session"] in c["args"] for c in execs), "warm G4 pinged while job b runs")
        self.gate("release", "--lease", b["lease"])
        n = len([c for c in self.w()["calls"] if c["args"][0] == "exec"])
        self.gate("tick")
        self.gate("tick")
        calls = self.w()["calls"]
        self.assertEqual(len([c for c in calls if c["args"][0] == "exec"]), n, "no pings once idle past grace")
        self.assertFalse(any(c["args"][0] == "stop" for c in calls), "the gateway never stops a VM on idle")
        self.assertEqual(self.gate("log", "--grep", "keepalive_stopped").stdout.count("keepalive_stopped"), 2)


if __name__ == "__main__":
    unittest.main()
