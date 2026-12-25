"""Tests for colab-overflow against a fake ssh and gateway; no account calls. Run: python3 -m unittest discover colab-gateway/tests"""
import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "scripts" / "colab-overflow"

# Runs remote commands locally under $FAKE_ROOT. The job script itself is replaced by $FAKE_MODE.
FAKE_SSH = r"""#!/usr/bin/env python3
import os, shlex, subprocess, sys
if "-O" in sys.argv: sys.exit(0)
command, root, mode = sys.argv[-1] if "receive-pack" not in " ".join(sys.argv) else " ".join(sys.argv[sys.argv.index("root@colab") + 1:]), os.environ["FAKE_ROOT"], os.environ["FAKE_MODE"]
if "/job-" in command:
    job, repo, head, snap = shlex.split(command)[2:6]
    git = ["git", "-C", f"{root}/repos/{repo}"]
    open(f"{root}/files", "w").write(subprocess.check_output([*git, "ls-tree", "-r", "--name-only", snap], text=True))
    open(f"{root}/tracked", "w").write(subprocess.check_output([*git, "show", f"{snap}:tracked.txt"], text=True))
    open(f"{root}/argv", "w").write(command)
    print("some output", flush=True)
    if mode.startswith("rc"): print(f"@@ovf-rc {job} {mode[2:]}", file=sys.stderr)
    if mode == "infra": print(f"@@ovf-infra {job} pnpm install", file=sys.stderr)
    sys.exit(255 if mode == "drop" else 0)
script = sys.stdin.read() if command.startswith("bash -s") else None
if script and "apt-get" in script: sys.exit(1 if mode == "noprepare" else 0)
fix = lambda text: text.replace("/content/overflow", root)
if script is None: sys.exit(subprocess.call(["sh", "-c", fix(command)]))
sys.exit(subprocess.run(["sh", "-c", fix(command)], input=fix(script), text=True).returncode)
"""


class OverflowTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.tmp = Path(scratch.name)
        self.repo, self.root = self.tmp / "proj", self.tmp / "remote"
        (self.root / "repos").mkdir(parents=True)
        self.repo.mkdir()
        self.runtimes = [{"session": "s1", "state": "leased", "job": "overflow-cpu-1"}, {"session": "other", "state": "leased", "job": "vsl-v2-ffmpeg"}]
        self.script("ssh", FAKE_SSH)
        self.git("init", "-q", "-b", "work")
        for name in ("tracked.txt", "gone.txt"):
            (self.repo / name).write_text("old\n")
        (self.repo / ".gitignore").write_text("node_modules/\nignored.txt\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "first")

    def script(self, name, text):
        path = self.tmp / name
        path.write_text(text)
        path.chmod(0o755)
        return str(path)

    def git(self, *args):
        ident = ["-c", "user.name=t", "-c", "user.email=t@t"]
        return subprocess.run(["git", *ident, *args], cwd=self.repo, check=True, capture_output=True, text=True).stdout

    def call(self, *args, mode="rc0", **env):
        gate = self.script("gate", f"#!/bin/sh\ncat <<'E'\n{json.dumps({'runtimes': self.runtimes})}\nE\n")
        full = {**os.environ, "COLAB_OVERFLOW_STATE": str(self.tmp / "state"), "COLAB_OVERFLOW_RUN": str(self.tmp / "run"), "COLAB_OVERFLOW_GATE": gate,
                "COLAB_OVERFLOW_SSH": str(self.tmp / "ssh"), "FAKE_ROOT": str(self.root), "FAKE_MODE": mode, **env}
        return subprocess.run([str(TOOL), *args], cwd=self.repo, env=full, capture_output=True, text=True, timeout=60)

    def run_job(self, mode="rc0", *flags, **env):
        return self.call("run", "--wait", "0", "--node", "22.20.0", *flags, "--", "true", mode=mode, **env)

    def test_snapshot_is_the_worktree_and_the_worktree_is_untouched(self):
        (self.repo / "tracked.txt").write_text("staged\n")
        self.git("add", "tracked.txt")
        (self.repo / "tracked.txt").write_text("newest\n")
        (self.repo / "gone.txt").unlink()
        (self.repo / "new.txt").write_text("new\n")
        (self.repo / "ignored.txt").write_text("x")
        for secret in (".env", ".env.local", "deploy.pem", "client_secret.json"):
            (self.repo / secret).write_text("hush")
        (self.repo / "node_modules").symlink_to(self.tmp)
        before = (self.git("status", "--porcelain"), self.git("diff", "--cached"), self.git("count-objects", "-v"), self.git("for-each-ref"), self.git("stash", "list"))
        done = self.run_job()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual((self.root / "files").read_text().split(), [".gitignore", "new.txt", "tracked.txt"])
        self.assertEqual((self.root / "tracked").read_text(), "newest\n")
        after = (self.git("status", "--porcelain"), self.git("diff", "--cached"), self.git("count-objects", "-v"), self.git("for-each-ref"), self.git("stash", "list"))
        self.assertEqual(before, after)

    def test_a_named_commit_is_tested_without_local_edits(self):
        (self.repo / "tracked.txt").write_text("edited\n")
        self.assertEqual(self.run_job("rc0", "--commit", "HEAD").returncode, 0)
        self.assertEqual((self.root / "tracked").read_text(), "old\n")
        self.assertEqual(self.run_job("rc0", "--commit", "nope").returncode, 1)

    def test_the_commands_exit_code_comes_back(self):
        for code in (0, 1, 7, 137):
            self.assertEqual(self.run_job(f"rc{code}").returncode, code)

    def test_no_answer_is_never_a_pass_or_a_fail(self):
        for mode in ("drop", "infra", "noprepare"):
            done = self.run_job(mode)
            self.assertEqual(done.returncode, 75, mode)
            self.assertIn("NO RESULT", done.stderr)

    def test_only_overflow_leases_are_used(self):
        self.runtimes = self.runtimes[1:]
        done = self.run_job()
        self.assertEqual(done.returncode, 75)
        self.assertIn("no Colab runtime is held", done.stderr)

    def test_a_stalled_gateway_does_not_stop_a_known_runtime(self):
        self.assertEqual(self.run_job().returncode, 0)
        seen = self.tmp / "run/sessions.json"
        stalled = {"COLAB_OVERFLOW_GATE": self.script("stalled", "#!/bin/sh\nexec sleep 30\n"), "COLAB_OVERFLOW_GATE_TIMEOUT": "1"}
        for age, code in ((0, 0), (1000, 0), (4000, 75)):
            then = time.time() - age
            os.utime(seen, (then, then))
            self.assertEqual(self.run_job(**stalled).returncode, code, age)

    def test_one_browser_run_at_a_time_and_others_keep_going(self):
        import fcntl
        import shlex
        self.assertEqual(self.run_job("rc0", "--browser").returncode, 0)
        self.assertEqual(shlex.split((self.root / "argv").read_text())[-1], "1")
        with open(self.tmp / "run/browser", "w") as other:
            fcntl.flock(other, fcntl.LOCK_EX)
            done = self.run_job("rc0", "--browser")
            self.assertEqual(done.returncode, 75)
            self.assertIn("another browser run", done.stderr)
            for forgot in ("pnpm exec playwright test a.spec.ts", "pnpm build && pnpm test:e2e"):
                self.assertEqual(self.run_job(forgot).returncode, 75, forgot)
            self.assertEqual(self.run_job().returncode, 0)

    def test_a_busy_runtime_says_run_locally(self):
        import fcntl
        (self.tmp / "run").mkdir()
        with open(self.tmp / "run/s1.slot0", "w") as first:
            fcntl.flock(first, fcntl.LOCK_EX)
            self.assertEqual(self.run_job().returncode, 0)  # the second slot is free
            self.assertEqual(self.run_job("rc0", "--whole").returncode, 75)
            with open(self.tmp / "run/s1.slot1", "w") as second:
                fcntl.flock(second, fcntl.LOCK_EX)
                self.assertEqual(self.run_job().returncode, 75)

    def test_a_remote_database_url_never_leaves_the_laptop(self):
        import base64
        import shlex
        self.run_job(DATABASE_URL="postgresql://boss:hunter2@db.example.com/prod")
        sent = base64.b64decode(shlex.split((self.root / "argv").read_text())[11]).decode()
        self.assertNotIn("hunter2", sent)
        self.run_job(DATABASE_URL="postgresql://vsl:local@127.0.0.1:55432/mine")
        self.assertIn("vsl:local@127.0.0.1:@PGPORT@/mine", base64.b64decode(shlex.split((self.root / "argv").read_text())[11]).decode())


if __name__ == "__main__":
    unittest.main()
