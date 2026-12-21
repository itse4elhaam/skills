"""Tests for agent-guard. Pure checks against a fake /proc and a mock colab-gate; nothing is executed.
Run: python3 -m unittest discover -s agent-guardrails/tests"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
GUARD = HERE.parent / "scripts" / "agent-guard"
SAFE_INSTALL = HERE.parent / "scripts" / "safe-install"

BLOCK = [
    ("colab-stop", "colab stop --all"),
    ("colab-stop", "false && colab stop -s gate-g4-7"),
    ("colab-stop", "COLAB_GUARD_REAL=/x colab --logtostderr stop -s s1"),
    ("colab-stop", "timeout 30 ~/.local/share/uv/tools/google-colab-cli/bin/colab stop -s s1"),
    ("colab-stop", "colab sessions --all"),
    ("colab-raw", "~/.local/share/uv/tools/google-colab-cli/bin/python3 -m colab_cli stop -s s1"),
    ("colab-raw", "uvx --from google-colab-cli colab stop -s s1"),
    ("colab-gate-stop", "colab-gate release -s gate-g4-7 --stop"),
    ("colab-gate-stop", "colab-gate release --all"),
    ("colab-gate-stop", "colab-gate release --all --stop --user-confirmed"),
    ("capped-systemctl", "systemctl --user stop capped-heavy-2370330.scope"),
    ("capped-systemctl", "systemctl --user kill 'capped-*'"),
    ("kill-render", "pkill -f 'vstore.py render'"),
    ("kill-render", "killall ffmpeg"),
    ("kill-render", "kill $(pgrep -f remotion)"),
    ("kill-render", "pgrep ffmpeg | xargs kill -9"),
    ("kill-render", "kill -9 4242"),
    ("kill-render", "kill -TERM -- -5151"),
    ("kill-render", "kill -9 -1"),
    ("rm-protected", "rm -rf ~/Videos/editing/podcast"),
    ("rm-protected", "rm -fr $HOME/workspace/content/renders"),
    ("rm-protected", "cd ~/workspace/content && rm -rf build"),
    ("rm-protected", "rm -r -- ~/.t3/worktrees"),
    ("rm-protected", "rm ~/Videos/editing/*.mp4"),
    ("rm-protected", "rm -rf ~"),
    ("rm-protected", "rm -rf ~/workspace"),
    ("rm-protected", "sudo rm -rf ~/GoogleDrive-TrueDevs/x"),
    ("rm-protected", "find ~/Videos -name '*.tmp' -delete"),
    ("rm-protected", "find ~/Videos -exec rm {} +"),
    ("rm-protected", "bash -lc 'rm -rf ~/.t3'"),
    ("rm-protected", "eval rm -rf ~/Videos"),
    ("rm-protected", "bash <<'EOF'\nset -e\nrm -rf ~/Videos/old\nEOF"),
    ("rm-protected", "echo ok\nrm -rf ~/Videos"),
    ("drive-delete", "rclone purge gdrive:renders"),
    ("rm-protected", "evidence -- rm -rf ~/Videos/x"),
    ("rm-protected", "evidence -c 'rm -rf ~/Videos/x'"),
    ("t3-state-db", "sqlite3 ~/.t3/userdata/statev2.sqlite 'delete from threads'"),
    ("t3-state-db", "sqlite3 ~/.t3/userdata/state.sqlite"),
    ("t3-state-db", "echo x > ~/.t3/userdata/statev2.sqlite"),
    ("t3-state-db", "mv ~/.t3/userdata/statev2.sqlite /tmp/"),
    ("t3-state-db", "cp /tmp/db ~/.t3/userdata/statev2.sqlite"),
    ("t3-state-db", "python3 -c \"import sqlite3; sqlite3.connect('/home/x/.t3/userdata/statev2.sqlite').execute('UPDATE t SET a=1')\""),
    ("t3-state-db", "python3 - <<EOF\nimport sqlite3\nc=sqlite3.connect('~/.t3/userdata/statev2.sqlite')\nc.execute('DELETE FROM x')\nEOF"),
]

ALLOW = [
    "git commit -m 'block colab stop --all and rm -rf ~/Videos'",
    "echo rm -rf ~/Videos",
    "grep -rn 'colab stop' .",
    "colab exec -s s1 --timeout 0 -f job.py",
    "colab sessions",
    "colab-gate release --lease L8",
    "colab-gate release -s gate-l4-2 --stop --user-confirmed",
    "colab-gate status --json",
    "systemctl --user status capped-heavy-1.scope",
    "systemctl --user stop colab-gate-tick.timer",
    "kill 777",
    "kill %1",
    "pkill -P $$ sleep",
    "pgrep -af ffmpeg",
    "rm -rf /tmp/build ./node_modules",
    "rm ~/Videos/editing/one-file.mp4",
    "ls ~/Videos",
    "rm -rf $OUT_DIR",
    "sqlite3 -readonly ~/.t3/userdata/statev2.sqlite 'select count(*) from threads'",
    "cp ~/.t3/userdata/statev2.sqlite /tmp/backup.sqlite",
    "cat > /tmp/notes.sh <<'EOF'\nrm -rf ~/Videos\ncolab stop --all\nEOF",
    "rclone ls gdrive:renders",
    "AGENT_GUARD_CONFIRMED=rm-protected rm -rf ~/Videos/editing/scratch",
    "AGENT_GUARD_CONFIRMED=kill-render,capped-systemctl systemctl --user stop capped-x.scope",
]


class GuardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = Path(tempfile.mkdtemp(prefix="agent-guard-test-"))
        proc = cls.tmp / "proc"
        for pid, cgroup, cmd in [
            (4242, "0::/user.slice/app.slice/other.scope\n", "ffmpeg\0-i\0in.mp4\0out.mp4\0"),
            (5151, "0::/user.slice/app.slice/capped-heavy-9.scope\n", "python3\0job.py\0"),
            (777, "0::/user.slice/app.slice/tmux.scope\n", "sleep\0100\0"),
        ]:
            d = proc / str(pid)
            d.mkdir(parents=True)
            (d / "cgroup").write_text(cgroup)
            (d / "cmdline").write_bytes(cmd.encode())
        cls.bin = cls.tmp / "bin"
        cls.bin.mkdir()
        cls.env = dict(os.environ, AGENT_GUARD_PROC=str(proc), AGENT_GUARD_STATE_DIR=str(cls.tmp / "state"),
                       PATH=f"{cls.bin}:/usr/bin:/bin")

    def check(self, cmd: str, env: dict | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(GUARD), "check", "--cwd", str(Path.home()), "--", cmd],
                              env=env or self.env, text=True, capture_output=True, timeout=30)

    def test_blocks(self) -> None:
        for rule, cmd in BLOCK:
            with self.subTest(cmd=cmd):
                r = self.check(cmd)
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn(f"BLOCKED ({rule})", r.stderr)
                self.assertIn("Why:", r.stderr)
                self.assertIn("Instead:", r.stderr)

    def test_allows(self) -> None:
        for cmd in ALLOW:
            with self.subTest(cmd=cmd):
                r = self.check(cmd)
                self.assertEqual(r.returncode, 0, r.stderr)

    def test_colab_rules_have_no_override(self) -> None:
        r = self.check("AGENT_GUARD_CONFIRMED=colab-stop colab stop --all")
        self.assertEqual(r.returncode, 2)
        self.assertIn("no override", r.stderr)

    def test_hook_payloads_for_each_host(self) -> None:
        payloads = [
            ("claude", {"tool_name": "Bash", "cwd": "/tmp", "tool_input": {"command": "colab stop --all"}}),
            ("codex", {"tool_name": "Bash", "cwd": "/tmp", "tool_input": {"command": ["bash", "-lc", "colab stop --all"]}}),
            ("opencode", {"tool": "bash", "cwd": "/tmp", "args": {"command": "colab stop --all"}}),
        ]
        for host, data in payloads:
            with self.subTest(host=host):
                r = subprocess.run([sys.executable, str(GUARD), "hook", "--host", host], input=json.dumps(data),
                                   env=self.env, text=True, capture_output=True, timeout=30)
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn("colab-stop", r.stderr)
        ok = {"tool_name": "Read", "tool_input": {"file_path": "/etc/hosts"}}
        for raw in (json.dumps(ok), "not json", ""):
            r = subprocess.run([sys.executable, str(GUARD), "hook"], input=raw, env=self.env, text=True,
                               capture_output=True, timeout=30)
            self.assertEqual(r.returncode, 0, "non-shell tools and broken input are allowed (fail open)")

    def test_delegated_colab_only_render(self) -> None:
        gate = self.bin / "colab-gate"
        gate.write_text("#!/bin/sh\ncase \"$3\" in *libx264*) echo 'local rendering is off; use colab-gate run' >&2; exit 3;;"
                        " *boom*) exit 1;; esac\nexit 0\n")
        gate.chmod(0o755)
        try:
            r = self.check("ffmpeg -i a.mov -c:v libx264 out.mp4")
            self.assertEqual(r.returncode, 2)
            self.assertIn("colab-only-render", r.stderr)
            self.assertIn("local rendering is off", r.stderr)
            self.assertEqual(self.check("ffmpeg -i a.mov -c copy out.mp4").returncode, 0)
            self.assertEqual(self.check("ffmpeg boom").returncode, 0, "other non-zero exits allow")
            self.assertEqual(self.check("git commit -m 'block ffmpeg -c:v libx264 locally'").returncode, 0,
                             "text that only mentions a render is not sent as a command")
            self.assertEqual(self.check("cat > notes.md <<'EOF'\nffmpeg -c:v libx264 x.mp4\nEOF").returncode, 0)
            self.assertEqual(self.check("cd /tmp && ffmpeg -i a -c:v libx264 b.mp4").returncode, 2)
            self.assertEqual(self.check("bash <<EOF\nffmpeg -i a -c:v libx264 b.mp4\nEOF").returncode, 2)
        finally:
            gate.unlink()
        self.assertEqual(self.check("ffmpeg -i a.mov -c:v libx264 out.mp4").returncode, 0, "missing gate allows")


MOCK_GH = """#!/bin/sh
# Mock gh: logs its args; `pr view [N]` prints $MOCK_GH_DIR/pr-<N|current>.json, `api graphql` prints node.json.
echo "$*" >> "$MOCK_GH_DIR/calls.log"
if [ "$1" = pr ] && [ "$2" = view ]; then
  case "$3" in -*|"") n=current ;; *) n=$3 ;; esac
  f="$MOCK_GH_DIR/pr-$n.json"
  [ -f "$f" ] || { echo "no pull requests found for $n" >&2; exit 1; }
  /bin/cat "$f"; exit 0
fi
if [ "$1" = api ] && [ "$2" = graphql ]; then /bin/cat "$MOCK_GH_DIR/node.json"; exit 0; fi
exit 0
"""
VSL = "TrueDevs-Inc/vsl-studio-v2"


def _pr(number: int, *statuses: tuple[str, str]) -> str:
    return json.dumps({"number": number, "headRefOid": "abc123def4567890",
                       "statusCheckRollup": [{"__typename": "StatusContext", "context": c, "state": s}
                                             for c, s in statuses]
                       + [{"__typename": "CheckRun", "name": "CI", "conclusion": "FAILURE"}]})


class LocalCiMergeTest(unittest.TestCase):
    """local-ci-merge and base-branch-push, against throwaway git repos and a mock gh. Nothing reaches GitHub."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = Path(tempfile.mkdtemp(prefix="agent-guard-localci-"))
        cls.mock = cls.tmp / "gh"
        cls.mock.mkdir()
        cls.bin = cls.tmp / "bin"
        cls.bin.mkdir()
        (cls.bin / "gh").write_text(MOCK_GH)
        (cls.bin / "gh").chmod(0o755)
        git = shutil.which("git")
        assert git
        (cls.bin / "git").symlink_to(git)
        cls.nogh = cls.tmp / "nogh"
        cls.nogh.mkdir()
        (cls.nogh / "git").symlink_to(git)
        clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        cls.env = dict(clean, PATH=str(cls.bin), MOCK_GH_DIR=str(cls.mock),
                       AGENT_GUARD_STATE_DIR=str(cls.tmp / "state"), AGENT_GUARD_PROC=str(cls.tmp / "proc"))
        cls.scoped = cls._repo("vsl", f"git@github.com:{VSL}.git", "feat")
        cls.scoped_dev = cls._repo("vsl-dev", f"https://github.com/{VSL}.git", "dev")
        cls.other = cls._repo("other", "git@github.com:itse4elhaam/skills.git", "main")
        (cls.mock / "pr-55.json").write_text(_pr(55))
        (cls.mock / "pr-56.json").write_text(_pr(56, ("local-ci", "FAILURE")))
        (cls.mock / "pr-57.json").write_text(_pr(57, ("other", "SUCCESS"), ("local-ci", "SUCCESS")))
        (cls.mock / "pr-current.json").write_text(_pr(58))
        (cls.mock / "node.json").write_text(json.dumps(
            {"data": {"node": {"number": 55, "repository": {"nameWithOwner": VSL}}}}))

    @classmethod
    def _repo(cls, name: str, url: str, branch: str) -> Path:
        d = cls.tmp / name
        d.mkdir()
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        for args in (["init", "-q", "-b", branch], ["remote", "add", "origin", url],
                     ["-c", "user.email=t@e", "-c", "user.name=t", "-c", "commit.gpgsign=false",
                      "commit", "-q", "--allow-empty", "-m", "init"]):
            subprocess.run(["git", *args], cwd=d, env=env, check=True, capture_output=True)
        return d

    def setUp(self) -> None:
        (self.mock / "calls.log").unlink(missing_ok=True)

    def check(self, cmd: str, cwd: Path, env: dict | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(GUARD), "check", "--cwd", str(cwd), "--", cmd],
                              env=env or self.env, text=True, capture_output=True, timeout=30)

    def gh_calls(self) -> list[str]:
        log = self.mock / "calls.log"
        return log.read_text().splitlines() if log.exists() else []

    def assertBlocked(self, rule: str, cmd: str, cwd: Path, env: dict | None = None) -> str:
        r = self.check(cmd, cwd, env)
        self.assertEqual(r.returncode, 2, f"{cmd!r} should be blocked\n{r.stderr}")
        self.assertIn(f"BLOCKED ({rule})", r.stderr)
        self.assertIn("Instead:", r.stderr)
        return r.stderr

    def assertAllowed(self, cmd: str, cwd: Path) -> None:
        r = self.check(cmd, cwd)
        self.assertEqual(r.returncode, 0, f"{cmd!r} should be allowed\n{r.stderr}")

    def test_blocks_gh_pr_merge_without_green_local_ci(self) -> None:
        err = self.assertBlocked("local-ci-merge", "gh pr merge 55 --squash --delete-branch", self.scoped)
        self.assertIn("missing", err)
        self.assertIn("failure", self.assertBlocked("local-ci-merge", "gh pr merge 56 --merge", self.scoped))
        self.assertBlocked("local-ci-merge", "gh pr merge", self.scoped)  # current branch's PR
        self.assertBlocked("local-ci-merge", "gh pr merge --auto --squash 55", self.scoped)
        self.assertBlocked("local-ci-merge", "gh pr merge --admin -b 'ship it' 55", self.scoped)
        self.assertBlocked("local-ci-merge", f"cd {self.scoped} && gh pr merge 55", Path.home())

    def test_blocks_scoped_repo_named_from_elsewhere(self) -> None:
        self.assertBlocked("local-ci-merge", f"gh pr merge https://github.com/{VSL}/pull/55", self.other)
        self.assertBlocked("local-ci-merge", f"gh pr merge 55 -R {VSL}", self.other)
        self.assertBlocked("local-ci-merge", f"gh pr merge 55 --repo={VSL.lower()}", self.other)
        self.assertIn(f"--repo {VSL.lower()}", self.gh_calls()[-1])

    def test_blocks_api_and_graphql_merges(self) -> None:
        self.assertBlocked("local-ci-merge", f"gh api -X PUT repos/{VSL}/pulls/55/merge -f merge_method=squash",
                           self.other)
        self.assertBlocked("local-ci-merge", "gh api --method PUT 'repos/{owner}/{repo}/pulls/55/merge'", self.scoped)
        self.assertBlocked("local-ci-merge", f"curl -s -X PUT -H 'Authorization: Bearer x' "
                           f"https://api.github.com/repos/{VSL}/pulls/55/merge", self.other)
        self.assertBlocked("local-ci-merge", "gh api graphql -f query='mutation { mergePullRequest(input: "
                           "{pullRequestId: \"PR_kwDOabc\"}) { clientMutationId } }'", self.other)
        self.assertIn("id=PR_kwDOabc", "\n".join(self.gh_calls()))
        self.assertBlocked("local-ci-merge", "gh api graphql -f query=@merge.graphql -F id=$PR_ID "
                           "-f op=enablePullRequestAutoMerge", self.scoped)

    def test_allows_green_local_ci_other_repos_and_non_merges(self) -> None:
        self.assertAllowed("gh pr merge 57 --squash", self.scoped)
        self.assertAllowed(f"gh pr merge https://github.com/{VSL}/pull/57", self.other)
        self.assertAllowed("gh pr merge 3 --squash", self.other)
        self.assertAllowed("gh pr merge 55 -R itse4elhaam/skills", self.scoped)
        self.assertAllowed("gh pr merge 55 --disable-auto", self.scoped)
        self.assertAllowed(f"gh api repos/{VSL}/pulls/55/merge", self.other)  # GET: is it merged?
        self.assertAllowed("gh pr view 55 --json state", self.scoped)
        self.assertAllowed("git commit -m 'gh pr merge 55 is now guarded'", self.scoped)
        self.assertAllowed("echo gh pr merge 55", self.scoped)
        self.assertAllowed("AGENT_GUARD_CONFIRMED=local-ci-merge gh pr merge 55", self.scoped)
        self.assertEqual([c for c in self.gh_calls() if "pr view 3 " in c], [], "other repos never query GitHub")

    def test_unverifiable_merge_is_blocked(self) -> None:
        env = dict(self.env, PATH=str(self.nogh))
        err = self.assertBlocked("local-ci-merge", "gh pr merge 55", self.scoped, env)
        self.assertIn("unconfirmed", err)
        self.assertIn("unconfirmed", self.assertBlocked("local-ci-merge", "gh pr merge 99", self.scoped))

    def test_base_branch_push(self) -> None:
        for cmd in ("git push origin dev", "git push origin HEAD:dev", "git push -f origin +feat:refs/heads/main",
                    "git push origin --delete dev", "git push --all origin",
                    f"git push git@github.com:{VSL}.git main"):
            with self.subTest(cmd=cmd):
                self.assertBlocked("base-branch-push", cmd, self.scoped)
        self.assertBlocked("base-branch-push", "git push", self.scoped_dev)
        self.assertBlocked("base-branch-push", f"git -C {self.scoped_dev} push", Path.home())
        for cmd in ("git push origin feat", "git push -u origin feat", "git push", "git push --dry-run origin dev",
                    "git push origin --tags", "AGENT_GUARD_CONFIRMED=base-branch-push git push origin dev"):
            with self.subTest(cmd=cmd):
                self.assertAllowed(cmd, self.scoped)
        self.assertAllowed("git push origin main", self.other)


class CredentialRetryTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="agent-guard-cred-"))
        self.env = dict(os.environ, AGENT_GUARD_STATE_DIR=str(self.tmp / "state"), PATH="/usr/bin:/bin")
        self.secret = self.tmp / "sudo-password"
        self.secret.write_text("x")
        os.utime(self.secret, (time.time() - 100, time.time() - 100))
        self.sudo = f"sudo -S -p '' apt-get update < {self.secret}"

    def post(self, command: str, output: str) -> subprocess.CompletedProcess:
        data = {"tool_name": "Bash", "cwd": "/tmp", "session_id": "s1", "tool_input": {"command": command},
                "tool_response": {"stdout": "", "stderr": output}}
        return subprocess.run([sys.executable, str(GUARD), "post-hook"], input=json.dumps(data), env=self.env,
                              text=True, capture_output=True, timeout=30)

    def check(self, command: str) -> int:
        return subprocess.run([sys.executable, str(GUARD), "check", "--cwd", "/tmp", "--", command], env=self.env,
                              text=True, capture_output=True, timeout=30).returncode

    def test_one_failure_blocks_until_a_newer_secret_appears(self) -> None:
        self.assertEqual(self.check(self.sudo), 0, "no failure recorded yet")
        self.assertEqual(self.post(self.sudo, "Sorry, try again.\nsudo: 1 incorrect password attempt").returncode, 0)
        self.assertEqual(self.check(self.sudo), 2, "same secret again is blocked")
        self.assertEqual(self.check("cat /tmp/other | sudo -S true"), 2, "any file not newer than the failure")
        self.assertEqual(self.check("sudo -n true"), 0, "non-password sudo is fine")
        self.secret.write_text("y")  # a fresh secret (mtime now, after the failure)
        self.assertEqual(self.check(self.sudo), 0)
        self.post(self.sudo, "")  # success clears the record
        os.utime(self.secret, (time.time() - 100, time.time() - 100))
        self.assertEqual(self.check(self.sudo), 0)

    def test_sshpass_is_tracked_per_host(self) -> None:
        cmd = f"sshpass -f {self.secret} ssh -p 22 elhaam@box1 uptime"
        self.post(cmd, "Permission denied, please try again.")
        self.assertEqual(self.check(cmd), 2)
        self.assertEqual(self.check(f"sshpass -f {self.secret} ssh elhaam@box2 uptime"), 0, "other hosts unaffected")
        self.assertEqual(self.check(f"AGENT_GUARD_CONFIRMED=credential-retry {cmd}"), 0)

    def test_post_hook_nudges_process_audits_to_machine_truth_once(self) -> None:
        r = self.post("ps aux | grep ffmpeg", "")
        self.assertIn("machine-truth", json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.post("pgrep -af remotion", "").stdout, "", "at most once per 10 minutes per session")
        self.assertEqual(self.post("machine-truth --json", "").stdout, "")
        self.assertEqual(self.post("ls -la", "").stdout, "")

    def test_evidence_records_command_and_output(self) -> None:
        ev = HERE.parent / "scripts" / "evidence"
        env = dict(self.env, EVIDENCE_DIR=str(self.tmp / "ev"))
        r = subprocess.run([sys.executable, str(ev), "-c", "echo hello; exit 3"], env=env, text=True,
                           capture_output=True, timeout=30)
        self.assertEqual(r.returncode, 3)
        self.assertEqual(r.stdout, "hello\n")
        path = r.stderr.strip().splitlines()[-1].split()[1]
        body = Path(path).read_text()
        for want in ("command: echo hello; exit 3", "exit: 3", "started: ", "hello"):
            self.assertIn(want, body)


class SafeInstallTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="safe-install-test-"))
        self.src = self.tmp / "guard"
        self.src.write_text("#!/bin/sh\n# colab-guard marker\necho guard 1.1\n")
        self.src.chmod(0o755)
        self.dest = self.tmp / "bin" / "colab"
        self.dest.parent.mkdir()
        self.dest.write_text("#!/bin/sh\necho REAL BINARY\n")
        self.dest.chmod(0o755)
        # An interactive alias must not matter: run through a shell where mv/cp prompt.
        self.env = dict(os.environ, BASH_ENV=str(self.tmp / "aliases.sh"))
        (self.tmp / "aliases.sh").write_text("shopt -s expand_aliases\nalias mv='mv -i'\nalias cp='cp -i'\n")

    def run_si(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["bash", str(SAFE_INSTALL), *args], env=self.env, text=True, capture_output=True,
                              timeout=30, stdin=subprocess.DEVNULL)

    def test_copy_replaces_and_verifies(self) -> None:
        r = self.run_si("--marker", "colab-guard marker", "--check", "--version", str(self.src), str(self.dest))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("colab-guard marker", self.dest.read_text())
        self.assertTrue(os.access(self.dest, os.X_OK))
        self.assertIn("verified", r.stdout)

    def test_link_mode_replaces_existing_file(self) -> None:
        r = self.run_si("--link", "--marker", "colab-guard marker", str(self.src), str(self.dest))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(os.path.realpath(self.dest), str(self.src.resolve()))

    def test_missing_marker_fails_loudly_and_keeps_old(self) -> None:
        r = self.run_si("--marker", "NOT THERE", str(self.src), str(self.dest))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("FAILED", r.stderr)
        self.assertIn("REAL BINARY", self.dest.read_text(), "the old file stays when verification fails")

    def test_failing_check_command_fails_loudly(self) -> None:
        bad = self.tmp / "bad"
        bad.write_text("#!/bin/sh\n# colab-guard marker\nexit 1\n")
        bad.chmod(0o755)
        r = self.run_si("--marker", "colab-guard marker", "--check", "--version", str(bad), str(self.dest))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("FAILED", r.stderr)


if __name__ == "__main__":
    unittest.main()
