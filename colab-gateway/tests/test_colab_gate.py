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
        }))
        fake = self.tmp / "colab"
        fake.write_text(f"#!/bin/sh\nexec {sys.executable} {FAKE} \"$@\"\n")
        fake.chmod(0o755)
        self.env = dict(os.environ, COLAB_GATE_STATE_DIR=str(self.tmp / "state"), COLAB_GATE_CONFIG=str(self.cfg),
                        COLAB_GATE_COLAB_BIN=str(fake), COLAB_GATE_COLAB_SESSIONS=str(self.sessions),
                        FAKE_COLAB_WORLD=str(self.world))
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

    def test_conservative_mode_stops_on_release_and_tick(self) -> None:
        self.set_world(balance=450.0)
        out = json.loads(self.gate("acquire", "--job", "x", "--timeout", "15", "--json").stdout)
        self.gate("release", "--lease", out["lease"])
        self.assertEqual(self.w()["assignments"], [])
        self.assertEqual(self.status()["mode"], "conservative")

    def test_mode_switch_releases_warm_runtime_but_not_foreign(self) -> None:
        out = json.loads(self.gate("acquire", "--job", "x", "--timeout", "15", "--json").stdout)
        self.gate("release", "--lease", out["lease"])
        self.set_world(assignments=self.w()["assignments"] + [{"name": "theirs", "endpoint": "ep-t", "accel": "NONE"}],
                       balance=499.0)
        self.gate("tick", "--force")
        names = [a["name"] for a in self.w()["assignments"]]
        self.assertEqual(names, ["theirs"])
        events = self.gate("log", "--grep", "mode_changed").stdout
        self.assertIn("conservative", events)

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


if __name__ == "__main__":
    unittest.main()
