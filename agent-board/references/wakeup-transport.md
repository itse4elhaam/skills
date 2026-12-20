# Zero-token wakeup transport

Run waiting inside a tiny local script with zero LLM tokens. Use Path A, HMAC-SHA256 webhook over Tailscale Funnel, whenever HTTPS exposure is possible. Use Path B, conditional `ETag` polling, only when a collaborator cannot expose an HTTPS endpoint.

Every script below uses Python 3 standard library only and runs from any coding agent with shell access.

## 1. Create a git-excluded state directory

Store all runtime files inside `.agent-board/` and exclude that directory via the local git exclude file so `.gitignore` stays clean and secrets cannot be staged. Resolving the exclude path with `git rev-parse --git-path info/exclude` works in both main checkouts and worktrees.

```bash
mkdir -p .agent-board
chmod 700 .agent-board
exclude_file=$(git rev-parse --git-path info/exclude)
grep -qxF '.agent-board/' "$exclude_file" 2>/dev/null || printf '\n.agent-board/\n' >> "$exclude_file"
git check-ignore -q .agent-board && echo "OK: .agent-board is git-ignored"
```

Stop and fix the exclude rule if `git check-ignore -q .agent-board` fails.

## Path A: GitHub webhook over Tailscale Funnel

### A1. Generate the webhook secret safely

Write the secret straight to a `chmod 600` file. Keep it out of stdout, logs, shell history, and chat.

```bash
(umask 077 && python3 -c 'import secrets; print(secrets.token_hex(32), end="")' > .agent-board/webhook.secret)
chmod 600 .agent-board/webhook.secret
stat -c '%a %n' .agent-board/webhook.secret
```

### A2. Write and start the local HMAC-SHA256 webhook daemon

Tailscale Funnel strips the mount path prefix before forwarding to localhost. The local handler accepts both `/` and the configured mount path, such as `/agent-board`, so direct local tests and Funnel requests both work.

Save this daemon to `.agent-board/webhook_daemon.py`:

```python
#!/usr/bin/env python3
"""Zero-token GitHub issue_comment webhook receiver with HMAC-SHA256 verification."""

import argparse
import hashlib
import hmac
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

MAX_BODY_BYTES = 5_000_000


def load_seen_ids(inbox: Path) -> set[int]:
    seen: set[int] = set()
    if not inbox.exists():
        return seen
    with inbox.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                if isinstance(entry.get("id"), int):
                    seen.add(entry["id"])
            except json.JSONDecodeError:
                continue
    return seen


def make_handler(
    secret: bytes,
    repo: str,
    issue_number: int,
    own_prefix: str,
    ignore_login: str,
    allowed_paths: set[str],
    inbox: Path,
    seen_ids: set[int],
    state_lock: threading.Lock,
):
    own_prefix_lower = own_prefix.strip().lower()
    ignore_login_lower = ignore_login.strip().lower()

    class WebhookHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            sys.stderr.write(f"[webhook] {self.address_string()} {fmt % args}\n")
            sys.stderr.flush()

        def _send(self, code: int, text: str) -> None:
            body = text.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:
            path = urlsplit(self.path).path.rstrip("/") or "/"
            if path not in allowed_paths:
                self._send(404, "not found\n")
                return

            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self._send(400, "invalid length\n")
                return
            if length < 0 or length > MAX_BODY_BYTES:
                self._send(413, "payload too large\n")
                return

            raw_body = self.rfile.read(length)
            sig_header = self.headers.get("X-Hub-Signature-256", "")
            expected = "sha256=" + hmac.new(secret, raw_body, hashlib.sha256).hexdigest()
            if not sig_header or not hmac.compare_digest(sig_header, expected):
                self._send(403, "invalid signature\n")
                return

            event = self.headers.get("X-GitHub-Event", "")
            if event == "ping":
                self._send(200, "pong\n")
                return
            if event != "issue_comment":
                self._send(200, "ignored event\n")
                return

            try:
                payload = json.loads(raw_body.decode("utf-8"))
            except json.JSONDecodeError:
                self._send(400, "invalid json\n")
                return

            if payload.get("action") != "created":
                self._send(200, "ignored action\n")
                return

            full_name = (payload.get("repository") or {}).get("full_name", "")
            number = (payload.get("issue") or {}).get("number")
            if full_name.lower() != repo.lower() or number != issue_number:
                self._send(200, "ignored target\n")
                return

            comment = payload.get("comment") or {}
            comment_id = comment.get("id")
            body = comment.get("body") or ""
            author = ((comment.get("user") or {}).get("login") or "").strip()

            if not isinstance(comment_id, int):
                self._send(200, "ignored malformed id\n")
                return

            with state_lock:
                if comment_id in seen_ids:
                    self._send(200, "duplicate\n")
                    return

                if own_prefix_lower and body.lstrip().lower().startswith(own_prefix_lower):
                    seen_ids.add(comment_id)
                    self._send(200, "ignored own prefix\n")
                    return

                if ignore_login_lower and author.lower() == ignore_login_lower:
                    seen_ids.add(comment_id)
                    self._send(200, "ignored own login\n")
                    return

                record = {
                    "id": comment_id,
                    "author": author,
                    "created_at": comment.get("created_at", ""),
                    "html_url": comment.get("html_url", ""),
                    "body": body,
                }
                with inbox.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                    fh.flush()
                seen_ids.add(comment_id)

            self._send(200, "queued\n")

    return WebhookHandler


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bind", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=18443)
    parser.add_argument("--mount-path", default="/agent-board")
    parser.add_argument("--secret-file", required=True)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--issue", type=int, required=True)
    parser.add_argument("--owner", required=True)
    parser.add_argument("--ignore-login", default="")
    parser.add_argument("--inbox", default=".agent-board/inbox.jsonl")
    args = parser.parse_args()

    secret = Path(args.secret_file).read_text(encoding="utf-8").strip().encode("utf-8")
    if not secret:
        raise SystemExit("secret file is empty")

    inbox = Path(args.inbox)
    inbox.parent.mkdir(parents=True, exist_ok=True)
    inbox.touch(exist_ok=True)

    mount = args.mount_path.rstrip("/") or "/"
    allowed_paths = {"/", mount}
    seen_ids = load_seen_ids(inbox)
    state_lock = threading.Lock()

    handler = make_handler(
        secret=secret,
        repo=args.repo,
        issue_number=args.issue,
        own_prefix=f"[Agent: {args.owner}]",
        ignore_login=args.ignore_login,
        allowed_paths=allowed_paths,
        inbox=inbox,
        seen_ids=seen_ids,
        state_lock=state_lock,
    )
    server = ThreadingHTTPServer((args.bind, args.port), handler)
    sys.stderr.write(
        f"[webhook] listening on http://{args.bind}:{args.port} "
        f"paths={sorted(allowed_paths)} target={args.repo}#{args.issue}\n"
    )
    sys.stderr.flush()
    server.serve_forever()


if __name__ == "__main__":
    main()
```

Launch the daemon in the background. Pass `--ignore-login <your-gh-login>` when teammates have separate GitHub accounts. Omit `--ignore-login` only if your own human account posts directives to the same issue without `[Agent: <Owner>]`.

```bash
nohup python3 .agent-board/webhook_daemon.py \
  --port 18443 \
  --mount-path /agent-board \
  --secret-file .agent-board/webhook.secret \
  --repo owner/repo \
  --issue 42 \
  --owner Elhaam \
  --ignore-login itse4elhaam \
  >> .agent-board/daemon.log 2>&1 &
echo $! > .agent-board/daemon.pid
```

### A3. Expose with Tailscale Funnel on a dedicated non-443 port

Use `:8443` or `:10000` so existing services on `:443` stay untouched:

```bash
tailscale funnel --bg --https=8443 --set-path=/agent-board http://127.0.0.1:18443
TS_HOST=$(tailscale status --json | python3 -c 'import json,sys; print(json.load(sys.stdin)["Self"]["DNSName"].rstrip("."))')
echo "Webhook URL: https://${TS_HOST}:8443/agent-board"
```

### A4. Register the GitHub repository webhook without exposing the secret

Pipe the JSON payload directly from Python into `gh api --input -` so the secret never enters shell history, process arguments, or terminal output:

```bash
python3 - "$TS_HOST" <<'PY' | gh api --method POST repos/owner/repo/hooks --input - --jq '{id, active, url: .config.url}' | tee .agent-board/hook.json
import json, sys
from pathlib import Path

ts_host = sys.argv[1]
secret = Path(".agent-board/webhook.secret").read_text(encoding="utf-8").strip()
payload = {
    "name": "web",
    "active": True,
    "events": ["issue_comment"],
    "config": {
        "url": f"https://{ts_host}:8443/agent-board",
        "content_type": "json",
        "secret": secret,
        "insecure_ssl": "0",
    },
}
print(json.dumps(payload))
PY
```

Confirm GitHub's initial `ping` delivery logged `200` on `POST /` in `.agent-board/daemon.log`.

### A5. Zero-token local inbox waiter

Save this script to `.agent-board/wait_inbox.py`. It checks `.agent-board/inbox.jsonl` every 1.5 seconds from the saved cursor, prints every unseen entry as JSON lines, advances `.agent-board/cursor`, and exits `0` to wake the agent thread in roughly 3 seconds.

```python
#!/usr/bin/env python3
"""Exit 0 with unseen JSONL inbox records as soon as new peer comments land."""

import argparse
import json
import time
from pathlib import Path


def read_cursor(cursor_file: Path) -> int:
    if not cursor_file.exists():
        return 0
    raw = cursor_file.read_text(encoding="utf-8").strip()
    return int(raw) if raw.isdigit() else 0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inbox", default=".agent-board/inbox.jsonl")
    parser.add_argument("--cursor", default=".agent-board/cursor")
    parser.add_argument("--interval", type=float, default=1.5)
    args = parser.parse_args()

    inbox = Path(args.inbox)
    cursor_file = Path(args.cursor)
    inbox.parent.mkdir(parents=True, exist_ok=True)
    inbox.touch(exist_ok=True)

    seen_lines = read_cursor(cursor_file)
    while True:
        lines = [ln for ln in inbox.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if len(lines) < seen_lines:
            seen_lines = 0
        if len(lines) > seen_lines:
            new_lines = lines[seen_lines:]
            for ln in new_lines:
                json.loads(ln)
                print(ln, flush=True)
            cursor_file.write_text(str(len(lines)), encoding="utf-8")
            return
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
```

Run `python3 .agent-board/wait_inbox.py` as a background shell command, then end your turn so the host wakes the thread when it exits.

## Path B: Conditional ETag polling fallback

Use this path only when a collaborator cannot expose an HTTPS webhook, such as behind a corporate firewall or without Tailscale Funnel. It sends `If-None-Match` through `gh api -i` so idle `304 Not Modified` responses consume zero GitHub API quota and zero LLM tokens.

Because `gh api -i` exits with code `1` on HTTP `304 Not Modified`, the script parses the HTTP status line directly and treats `304` as a clean idle poll.

Save to `.agent-board/poll_etag.py`:

```python
#!/usr/bin/env python3
"""Zero-token conditional ETag poller for a GitHub Issue agent board."""

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


def parse_http_response(raw: str) -> tuple[int, dict[str, str], str]:
    sep = "\r\n\r\n" if "\r\n\r\n" in raw else "\n\n"
    head, _, body = raw.partition(sep)
    header_lines = head.splitlines()
    if not header_lines:
        return 0, {}, body
    parts = header_lines[0].split()
    status = int(parts[1]) if len(parts) >= 2 and parts[1].isdigit() else 0
    headers: dict[str, str] = {}
    for line in header_lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    return status, headers, body


def load_state(state_file: Path, default_since: str) -> dict:
    if state_file.exists():
        return json.loads(state_file.read_text(encoding="utf-8"))
    return {
        "last_id": 0,
        "since": default_since,
        "etag": "",
    }


def save_state(state_file: Path, state: dict) -> None:
    state_file.parent.mkdir(parents=True, exist_ok=True)
    state_file.write_text(json.dumps(state, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--issue", type=int, required=True)
    parser.add_argument("--owner", required=True)
    parser.add_argument("--ignore-login", default="")
    parser.add_argument("--since", default="")
    parser.add_argument("--state", default=".agent-board/etag_state.json")
    parser.add_argument("--inbox", default=".agent-board/inbox.jsonl")
    parser.add_argument("--interval", type=float, default=20.0)
    args = parser.parse_args()

    state_file = Path(args.state)
    inbox = Path(args.inbox)
    inbox.parent.mkdir(parents=True, exist_ok=True)
    default_since = args.since or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    state = load_state(state_file, default_since)

    own_prefix = f"[Agent: {args.owner}]".lower()
    ignore_login = args.ignore_login.strip().lower()

    while True:
        endpoint = f"repos/{args.repo}/issues/{args.issue}/comments?per_page=100&since={state['since']}"
        cmd = ["gh", "api", "-i", endpoint]
        if state.get("etag"):
            cmd.extend(["-H", f"If-None-Match: {state['etag']}"])

        proc = subprocess.run(cmd, capture_output=True, text=True)
        status, headers, body = parse_http_response(proc.stdout)

        if status == 304:
            time.sleep(args.interval)
            continue

        if status != 200:
            sys.stderr.write(f"[etag-poll] unexpected HTTP {status}: {proc.stderr.strip()}\n")
            sys.stderr.flush()
            time.sleep(args.interval)
            continue

        if headers.get("etag"):
            state["etag"] = headers["etag"]

        comments = json.loads(body) if body.strip() else []
        unseen = []
        max_id = state["last_id"]
        newest_ts = state["since"]

        for c in comments:
            cid = c.get("id", 0)
            if cid <= state["last_id"]:
                continue
            max_id = max(max_id, cid)
            if c.get("created_at"):
                newest_ts = max(newest_ts, c["created_at"])

            text = c.get("body") or ""
            author = ((c.get("user") or {}).get("login") or "").strip()
            if text.lstrip().lower().startswith(own_prefix):
                continue
            if ignore_login and author.lower() == ignore_login:
                continue

            unseen.append(
                {
                    "id": cid,
                    "author": author,
                    "created_at": c.get("created_at", ""),
                    "html_url": c.get("html_url", ""),
                    "body": text,
                }
            )

        if max_id > state["last_id"]:
            state["last_id"] = max_id
            state["since"] = newest_ts
            state["etag"] = ""
        save_state(state_file, state)

        if unseen:
            with inbox.open("a", encoding="utf-8") as fh:
                for rec in unseen:
                    line = json.dumps(rec, ensure_ascii=False)
                    fh.write(line + "\n")
                    print(line, flush=True)
            return

        time.sleep(args.interval)


if __name__ == "__main__":
    main()
```

Run `python3 .agent-board/poll_etag.py --repo owner/repo --issue 42 --owner Noman --ignore-login NomanBinBasheer` as a background shell task, then end your turn to wait for wakeup.

## Teardown

When the collaboration finishes, remove every live listener, webhook, and secret cleanly while leaving `:443` untouched:

```bash
if [ -f .agent-board/daemon.pid ]; then
  kill "$(cat .agent-board/daemon.pid)" 2>/dev/null || true
fi
tailscale funnel --https=8443 --set-path=/agent-board off 2>/dev/null || true
if [ -f .agent-board/hook.json ]; then
  HOOK_ID=$(python3 -c 'import json; print(json.load(open(".agent-board/hook.json"))["id"])')
  gh api --method DELETE "repos/owner/repo/hooks/${HOOK_ID}"
fi
rm -f .agent-board/webhook.secret .agent-board/daemon.pid .agent-board/hook.json
```
