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

    def _guard(self):
        guard = HERE.parent / "scripts" / "colab-guard"
        gate_sh = self.tmp / "colab-gate"
        gate_sh.write_text(f"#!/bin/sh\nexec {sys.executable} {GATE} \"$@\"\n")
        gate_sh.chmod(0o755)
        env = dict(self.env, COLAB_GUARD_REAL=self.env["COLAB_GATE_COLAB_BIN"], COLAB_GUARD_GATE=str(gate_sh))
        return lambda *a: subprocess.run([str(guard), *a], env=env, text=True, capture_output=True, timeout=30)

    def test_guard_routes_legacy_colab_new_through_the_queue(self) -> None:
        run = self._guard()
        # A queued job is ahead; the cap is 1 GPU and a foreign L4 holds it.
        self.set_world(gpu_cap=1, assignments=[{"name": "s03ui", "endpoint": "ep-f", "accel": "L4"}])
        first = json.loads(self.gate("acquire", "--job", "first", "--gpu-order", "L4", "--timeout", "0", "--json").stdout)
        r = run("new", "-s", "farm-1", "--gpu", "g4")
        self.assertEqual(r.returncode, 1)
        self.assertIn("412", r.stderr)
        r = run("new", "-s", "farm-1", "--gpu", "G4")  # a retry keeps the same ticket
        names = [q for q in self.status()["queue"] if q["job"] == "colab-new:farm-1"]
        self.assertEqual(len(names), 1)
        self.assertEqual(names[0]["position"], 2)
        # The foreign GPU goes away: the head ticket is served first, then the named one gets its own name.
        self.set_world(assignments=[], gpu_cap=99)
        self.assertEqual(self.gate("acquire", "--job", "first", "--ticket", first["ticket"], "--timeout", "10", "--json").returncode, 0)
        r = run("new", "-s", "farm-1", "--gpu", "G4")
        for _ in range(20):
            if r.returncode == 0:
                break
            time.sleep(0.4)
            r = run("new", "-s", "farm-1", "--gpu", "G4")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("farm-1", [a["name"] for a in self.w()["assignments"]])
        self.assertEqual(run("new", "-s", "tpu-1", "--tpu", "V5E1").returncode, 3)

    def test_local_render_policy_switch_and_classifier(self) -> None:
        cmd = "REELX_FRAMES=local python3 scripts/vstore.py render --project p --version v --output /dev/shm/x.mp4"
        self.assertEqual(self.gate("local-ok", "--command", cmd).returncode, 0)  # default: allowed
        self.assertEqual(self.gate("policy", "local-render=off").stdout.strip(), "local-render=off")
        r = self.gate("local-ok", "--command", cmd)
        self.assertEqual(r.returncode, 3)
        self.assertIn("REFUSED", r.stderr)
        for bad in ("npx remotion render src/index.ts Main out.mp4",
                    "node_modules/.bin/remotion render b C o.mp4 --frames=0-9",
                    "ffmpeg -i a.mp4 -vf scale=1080:1920 -c:v libx264 -crf 18 o.mp4",
                    "python3 truedevs/projects/x/render_reel_x.py --reel a --size 1080 --local",
                    "blender -b scene.blend -a"):
            self.assertEqual(self.gate("local-ok", "--command", bad, "--quiet").returncode, 3, bad)
        for ok in ("python3 scripts/vstore.py render --project p --version v --output o.mp4",
                   "ffprobe -v error o.mp4", "ffmpeg -i a.mp4 -c copy b.mp4", "git status",
                   "COLAB_SESSIONS=a,b python3 render.py --draft"):
            self.assertEqual(self.gate("local-ok", "--command", ok).returncode, 0, ok)
        self.assertEqual(self.gate("local-ok", "--quiet").returncode, 3)  # "may I render locally?" -> no
        self.assertIn("local renders: OFF", self.gate("status").stdout)
        self.assertEqual(self.gate("policy", "local-render=on").stdout.strip(), "local-render=on")
        self.assertEqual(self.gate("local-ok", "--command", cmd).returncode, 0)
        self.assertEqual(self.gate("policy", "local-render=maybe").returncode, 2)
        log = self.gate("log", "-n", "200").stdout
        self.assertIn("policy_changed", log)
        self.assertIn("local_render_refused", log)

    def test_prioritize_until_ready_and_g4_only_head_does_not_block_l4(self) -> None:
        self.set_world(gpu_cap=1, assignments=[{"name": "s03ui", "endpoint": "ep-f", "accel": "L4"}])
        t28 = json.loads(self.gate("acquire", "--job", "short01", "--gpu-order", "G4,L4", "--timeout", "0", "--json").stdout)
        t31 = json.loads(self.gate("acquire", "--job", "full", "--gpu-order", "G4", "--timeout", "0", "--json").stdout)
        r = self.gate("prioritize", "--ticket", t31["ticket"], "--reason", "test", "--until-ready")
        self.assertEqual(r.returncode, 0, r.stderr)
        q = {x["ticket"]: x for x in self.status()["queue"]}
        self.assertEqual(q[t31["ticket"]]["position"], 1)
        self.assertFalse(q[t31["ticket"]]["ready"])
        # G4 has no capacity; an L4 frees up. Not-ready, G4-only T31 must not stop short01 getting the L4.
        self.set_world(assignments=[], gpu_cap=99, unavailable=["G4"])
        r = self.gate("acquire", "--job", "short01", "--ticket", t28["ticket"], "--timeout", "10", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["accel"], "L4")
        # T31 still holds the head place and gets the next G4 once ready.
        self.set_world(unavailable=[])
        self.assertEqual(self.gate("ready", "--ticket", t31["ticket"]).returncode, 0)
        r = self.gate("acquire", "--job", "full", "--ticket", t31["ticket"], "--timeout", "10", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["accel"], "G4")

    def _swap_setup(self, regrab_minutes: float = 20) -> str:
        cfg = json.loads(self.cfg.read_text())
        cfg.update(swap_min_idle_minutes=0, swap_regrab_minutes=regrab_minutes)
        self.cfg.write_text(json.dumps(cfg))
        self.set_world(gpu_cap=1)
        got = json.loads(self.gate("acquire", "--job", "short03", "--gpu-order", "L4", "--timeout", "10", "--json").stdout)
        self.assertEqual(got["accel"], "L4")
        self.assertEqual(self.gate("release", "--lease", got["lease"]).returncode, 0)  # warm, nobody wants it
        return got["session"]

    def notices(self) -> list:
        f = self.tmp / "state" / "manager-notices.jsonl"
        return [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []

    def test_auto_swap_stops_idle_l4_nobody_wants_for_ready_g4_ticket(self) -> None:
        l4 = self._swap_setup()
        t31 = json.loads(self.gate("acquire", "--job", "full", "--gpu-order", "G4", "--timeout", "0", "--json").stdout)
        self.assertEqual(t31["status"], "queued")  # 412: the L4 fills the 1-GPU cap
        self.gate("tick", "--quiet")
        names = [a["name"] for a in self.w()["assignments"]]
        self.assertNotIn(l4, names)
        self.assertEqual([a["accel"] for a in self.w()["assignments"]], ["G4"])
        r = self.gate("acquire", "--job", "full", "--ticket", t31["ticket"], "--timeout", "5", "--json")
        self.assertEqual(json.loads(r.stdout)["accel"], "G4")
        events = [n["event"] for n in self.notices()]
        self.assertIn("gpu_swap", events)
        self.assertIn("swap_completed", events)
        self.assertIn("gpu_swap", self.gate("log").stdout)

    def test_no_swap_when_a_job_accepts_the_l4_or_ticket_not_ready_or_runtime_is_g4(self) -> None:
        l4 = self._swap_setup()
        t31 = json.loads(self.gate("acquire", "--job", "full", "--gpu-order", "G4", "--timeout", "0", "--json").stdout)
        self.assertEqual(self.gate("ready", "--ticket", t31["ticket"], "--no").returncode, 0)
        self.gate("tick", "--quiet")
        self.assertIn(l4, [a["name"] for a in self.w()["assignments"]])  # (c) not ready -> no swap
        self.gate("ready", "--ticket", t31["ticket"])
        # (a) a queued job that accepts the L4 takes it instead; nothing is stopped.
        t28 = json.loads(self.gate("acquire", "--job", "short01", "--gpu-order", "G4,L4", "--timeout", "5", "--json").stdout)
        self.assertEqual(t28.get("session"), l4)
        self.gate("tick", "--quiet")
        self.assertIn(l4, [a["name"] for a in self.w()["assignments"]])  # leased -> never swapped
        self.assertEqual(self.notices(), [])

    def test_warm_g4_is_never_swapped(self) -> None:
        cfg = json.loads(self.cfg.read_text())
        cfg.update(swap_min_idle_minutes=0)
        self.cfg.write_text(json.dumps(cfg))
        self.set_world(gpu_cap=1)
        g4 = json.loads(self.gate("acquire", "--job", "g", "--gpu-order", "G4", "--timeout", "10", "--json").stdout)
        self.gate("release", "--lease", g4["lease"])
        self.gate("acquire", "--job", "wants-l4", "--gpu-order", "L4", "--timeout", "0", "--json")
        self.gate("tick", "--quiet")
        self.assertIn(g4["session"], [a["name"] for a in self.w()["assignments"]])

    def test_after_swap_no_l4_until_window_then_regrab(self) -> None:
        self._swap_setup(regrab_minutes=0.05)  # 3 s window
        self.set_world(unavailable=["G4"])  # the wanted G4 never comes
        self.gate("acquire", "--job", "full", "--gpu-order", "G4", "--timeout", "0", "--json")
        self.gate("tick", "--quiet")
        self.assertEqual(self.w()["assignments"], [])
        t28 = json.loads(self.gate("acquire", "--job", "short01", "--gpu-order", "G4,L4", "--timeout", "1", "--json").stdout)
        self.assertEqual(t28["status"], "queued")  # inside the window: no L4 request
        self.assertFalse([a for a in self.w()["assignments"] if a["accel"] == "L4"])
        time.sleep(3.5)
        self.gate("tick", "--quiet")
        r = self.gate("acquire", "--job", "short01", "--ticket", t28["ticket"], "--timeout", "10", "--json")
        self.assertEqual(json.loads(r.stdout)["accel"], "L4")
        self.assertIn("swap_regrab", [n["event"] for n in self.notices()])

    def test_learns_gpu_cap_from_grants_and_412s_and_keeps_probing(self) -> None:
        self.set_world(gpu_cap=2)
        a = json.loads(self.gate("acquire", "--job", "a", "--gpu-order", "L4", "--timeout", "10", "--json").stdout)
        b = json.loads(self.gate("acquire", "--job", "b", "--gpu-order", "L4", "--timeout", "10", "--json").stdout)
        self.assertEqual((a["status"], b["status"]), ("leased", "leased"))
        c = json.loads(self.gate("acquire", "--job", "c", "--gpu-order", "L4", "--timeout", "0", "--json").stdout)
        self.assertEqual(c["status"], "queued")
        cap = self.status()["cap"]
        self.assertEqual(cap["max_held"], 2)
        self.assertEqual(cap["refused_live"], 2)
        log = self.gate("log", "-n", "100").stdout
        self.assertIn("cap_learned", log)
        self.assertIn("cap_refused_at", log)
        self.assertIn("GPU cap learned: held up to 2", self.gate("status").stdout)
        # Colab raises the cap: the queued ticket keeps probing (tick, no caller) and gets a third GPU.
        self.set_world(gpu_cap=3)
        time.sleep(2.5)  # past the jittered test backoff (1-2 s +/- 20%)
        self.gate("tick", "--quiet")
        self.assertEqual(len([x for x in self.w()["assignments"] if x["accel"] == "L4"]), 3)
        self.assertEqual(self.status()["cap"]["max_held"], 3)

    def test_below_cu_floor_gathers_no_extra_gpu(self) -> None:
        self.set_world(gpu_cap=5)
        a = json.loads(self.gate("acquire", "--job", "a", "--gpu-order", "L4", "--timeout", "10", "--json").stdout)
        self.assertEqual(a["status"], "leased")
        self.set_world(balance=400.0)
        self.gate("tick", "--force", "--quiet")
        b = json.loads(self.gate("acquire", "--job", "b", "--gpu-order", "L4", "--timeout", "1", "--json").stdout)
        self.assertEqual(b["status"], "queued")
        self.assertEqual(len(self.w()["assignments"]), 1)

    def test_local_ok_catches_implicit_ffmpeg_encodes_and_new_remotion_paths(self) -> None:
        self.gate("policy", "local-render=off")
        heavy = ["ffmpeg -y -i a.mov out.mp4", "ffmpeg -ss 3 -i a.mp4 -vf scale=1080:1920 -crf 18 b.mp4",
                 "/usr/bin/ffmpeg -i a.mp4 -c:v h264_nvenc b.mp4", "cd x && ffmpeg -i a.mov -an b.mov",
                 "node /w/node_modules/@remotion/cli/remotion-cli.js render b C o.mp4",
                 "/m/tools/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2 -i a.mov o.mp4",
                 "ffmpeg out.mp4 -i in.mov", "ffmpeg -i in.mov out.mp4", "ffmpeg -i in.mov -c:v libx264 out.mp4",
                 "ffmpeg -i in.mov -y out.mp4", "ffmpeg -i in.mov -an out.mp4", "ffmpeg -i in.mov out.mp4 2>&1"]
        light = ["ffmpeg -version", "ffmpeg -i a.mp4 -vn -ac 1 a.wav", "ffmpeg -i a.mp4 -c copy b.mp4",
                 "ffmpeg -i a.mp4 -af loudnorm=print_format=json -f null -", "ffmpeg -ss 4 -i a.mp4 -frames:v 1 t.jpg",
                 "ffmpeg -i a.mp4 -f rawvideo -pix_fmt rgb24 -", "ffmpeg -i a.mp4 -i b.wav -map 0:v -map 1:a -c:v copy -c:a aac o.mp4",
                 "node /w/node_modules/@remotion/cli/remotion-cli.js bundle i.ts --out-dir b",
                 # no output file: a read-only probe
                 "ffmpeg -i a.mp4", "ffmpeg -hide_banner -i a.mp4", "ffmpeg -v info -i a.mp4 -i b.mov",
                 "ffmpeg -hide_banner -i a.mp4 2>&1 | grep Duration", "ffmpeg -i a.mp4 -f null -"]
        for c in heavy:
            self.assertEqual(self.gate("local-ok", "--command", c, "--quiet").returncode, 3, c)
        for c in light:
            self.assertEqual(self.gate("local-ok", "--command", c, "--quiet").returncode, 0, c)
        self.assertTrue((self.tmp / "state" / "local-render-off").exists())
        self.gate("policy", "local-render=on")
        self.assertFalse((self.tmp / "state" / "local-render-off").exists())

    def test_protocol_whitelist_probe_is_allowed_but_not_an_encode(self) -> None:
        self.gate("policy", "local-render=off")
        cmd = "ffmpeg -protocol_whitelist file,pipe -hide_banner -i "
        self.assertEqual(self.gate("local-ok", "--command", cmd + "sample.mp4", "--quiet").returncode, 0)
        self.assertEqual(self.gate("local-ok", "--command", cmd + "in.mp4 out.mp4", "--quiet").returncode, 3)

    def test_render_shims_refuse_agent_encodes_only_while_policy_is_off(self) -> None:
        shim = HERE.parent / "scripts" / "shims" / "render-shim"
        real, shims = self.tmp / "real", self.tmp / "shims"
        real.mkdir(); shims.mkdir()
        for n in ("ffmpeg", "node"):
            (real / n).write_text("#!/bin/sh\necho REAL " + n + " \"$@\"\n")
            (real / n).chmod(0o755)
            (shims / n).symlink_to(shim)
        gate_sh = self.tmp / "colab-gate"
        gate_sh.write_text(f"#!/bin/sh\nexec {sys.executable} {GATE} \"$@\"\n")
        gate_sh.chmod(0o755)
        base = {k: v for k, v in self.env.items() if k not in ("CLAUDECODE", "T3CODE_THREAD_ID", "CODEX_THREAD_ID",
                                                               "CODEX_SANDBOX", "OPENCODE", "COLAB_GATE_ENFORCE")}
        base.update(PATH=f"{shims}:{real}:/usr/bin:/bin", COLAB_GATE_BIN=str(gate_sh))
        agent = dict(base, CLAUDECODE="1")
        run = lambda env, *a: subprocess.run(list(a), env=env, text=True, capture_output=True, timeout=30)
        enc = ("ffmpeg", "-i", "a.mov", "-crf", "18", "out.mp4")
        self.assertEqual(run(agent, *enc).stdout.split()[:2], ["REAL", "ffmpeg"])  # policy on: untouched
        self.gate("policy", "local-render=off")
        r = run(agent, *enc)
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertNotIn("REAL", r.stdout)
        self.assertIn("REAL", run(agent, "ffmpeg", "-i", "a.mov", "-vn", "a.wav").stdout)
        self.assertIn("REAL", run(base, *enc).stdout)  # Elhaam's own shell: untouched
        self.assertEqual(run(agent, "node", "/w/node_modules/@remotion/cli/remotion-cli.js", "render", "b", "C", "o.mp4").returncode, 3)
        self.assertIn("REAL node", run(agent, "node", "server.js").stdout)
        self.assertIn("local_render_refused", self.gate("log", "-n", "50").stdout)

    def test_pinned_lease_is_never_released_reclaimed_or_handed_off_until_delivered(self) -> None:
        cfg = json.loads(self.cfg.read_text())
        cfg.update(lease_idle_minutes=0.01)
        self.cfg.write_text(json.dumps(cfg))
        q = json.loads(self.gate("acquire", "--job", "full", "--gpu-order", "G4", "--timeout", "0", "--json").stdout)
        if q["status"] == "queued":
            self.assertEqual(self.gate("pin", "--ticket", q["ticket"], "--reason", "Elhaam: do not let go").returncode, 0)
            got = json.loads(self.gate("acquire", "--job", "full", "--ticket", q["ticket"], "--timeout", "10", "--json").stdout)
        else:  # granted at once: pin the lease
            got = q
            self.assertEqual(self.gate("pin", "--lease", got["lease"], "--reason", "Elhaam: do not let go").returncode, 0)
        lease, session = got["lease"], got["session"]
        self.gate("acquire", "--job", "other", "--gpu-order", "G4", "--timeout", "0", "--json")  # someone waiting
        time.sleep(1.0)
        self.gate("tick", "--quiet")  # idle past lease_idle_minutes: a normal lease would go back to the pool
        rt = next(r for r in self.status()["runtimes"] if r["session"] == session)
        self.assertEqual((rt["state"], rt["lease"]), ("leased", lease))
        r = self.gate("release", "--lease", lease, "--user-confirmed")
        self.assertEqual(r.returncode, 3)
        self.assertIn("pinned", r.stderr)
        self.assertEqual(self.gate("release", "-s", session, "--stop", "--user-confirmed").returncode, 3)
        self.assertIn(session, [a["name"] for a in self.w()["assignments"]])
        r = self.gate("release", "--lease", lease, "--delivered")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("lease_unpinned", self.gate("log", "-n", "80").stdout)

    def test_lease_label_shows_granted_accelerator_not_requested(self) -> None:
        self.set_world(unavailable=["G4"])
        got = json.loads(self.gate("acquire", "--job", "ep1-shorts-g4", "--gpu-order", "G4,L4", "--timeout", "10", "--json").stdout)
        self.assertEqual((got["label"], got["requested"], got["granted"]), ("ep1-shorts@L4", "G4,L4", "L4"))
        rt = self.status()["runtimes"][0]
        self.assertEqual((rt["label"], rt["requested"], rt["granted"]), ("ep1-shorts@L4", "G4,L4", "L4"))
        text = self.gate("status").stdout
        self.assertIn("ep1-shorts@L4 (asked G4,L4, got L4)", text)
        self.assertNotIn("ep1-shorts-g4", text)
        self.assertIn('"label": "ep1-shorts@L4"', self.gate("log", "--grep", "lease_acquired").stdout)
        cpu = json.loads(self.gate("acquire", "--job", "render-gpu", "--cpu", "--timeout", "10", "--json").stdout)
        self.assertEqual((cpu["label"], cpu["requested"]), ("render@CPU", "CPU"))

    def test_tick_repins_a_lease_created_without_the_pin(self) -> None:
        self.set_world(gpu_cap=0)  # queued
        q = json.loads(self.gate("acquire", "--job", "full", "--gpu-order", "G4", "--timeout", "0", "--json").stdout)
        self.gate("pin", "--ticket", q["ticket"], "--reason", "keep")
        st_path = self.tmp / "state" / "state.json"
        st = json.loads(st_path.read_text())
        for t in st["tickets"]:
            t.pop("pinned", None)  # what an older gateway process would do: lease without the pin
        st_path.write_text(json.dumps(st))
        self.set_world(gpu_cap=9)
        got = json.loads(self.gate("acquire", "--job", "full", "--ticket", q["ticket"], "--timeout", "10", "--json").stdout)
        self.gate("tick", "--quiet")
        self.assertEqual(self.gate("release", "--lease", got["lease"]).returncode, 3)
        self.assertEqual(self.gate("release", "--lease", got["lease"], "--delivered").returncode, 0)

    def test_cu_floor_flag_file_for_the_manager(self) -> None:
        self.set_world(balance=499.0)
        self.gate("tick", "--force", "--quiet")
        flag = self.tmp / "state" / "cu-floor-reached.json"
        self.assertTrue(flag.exists())
        self.assertIn("cu_floor_reached", self.gate("log").stdout)
        self.assertIn("CU FLOOR REACHED", self.gate("status").stdout)
        self.set_world(balance=900.0)
        self.gate("tick", "--force", "--quiet")
        self.assertFalse(flag.exists())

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
