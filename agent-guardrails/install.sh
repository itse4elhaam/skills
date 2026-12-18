#!/usr/bin/env bash
# Install agent-guardrails for every agent host on this machine. Idempotent; safe to re-run.
#   - links agent-guard and safe-install into ~/.local/bin (verified with safe-install)
#   - registers the PreToolUse hook in ~/.claude/settings.json (Bash) and ~/.codex/hooks.json
#   - links the pi extension into ~/.pi/agent/extensions
# OpenCode's plugin is committed in the dotfiles repo (.config/opencode/plugins/agent-guard.ts).
# Use --check to report what is installed without changing anything.
set -euo pipefail
here=$(cd "$(dirname "$(realpath "$0")")" && pwd)
bin="$HOME/.local/bin"
check_only=0
[ "${1:-}" = "--check" ] && check_only=1


if [ "$check_only" = 1 ]; then
python3 - "$check_only" "$bin/agent-guard" <<'PY'
import json, os, sys
check_only, guard = sys.argv[1] == "1", sys.argv[2]
hook = {"type": "command", "command": f"{guard} hook --host HOST", "timeout": 10}
targets = [
    (os.path.expanduser("~/.claude/settings.json"), "Bash|Monitor", "claude", "hooks"),
    (os.path.expanduser("~/.codex/hooks.json"), ".*", "codex", "hooks"),
]
for (path, matcher, host, key), (event, sub) in [(t, e) for t in targets
                                                for e in (("PreToolUse", "hook"), ("PostToolUse", "post-hook"))]:
    real = os.path.realpath(path)
    data = json.load(open(real)) if os.path.exists(real) else {}
    pre = data.setdefault(key, {}).setdefault(event, [])
    cmd = hook["command"].replace("HOST", host).replace(" hook ", f" {sub} ")
    entry = next((e for e in pre if any(h.get("command") == cmd for h in e.get("hooks", []))), None)
    current = entry is not None and entry.get("matcher") == matcher
    print(f"{host} {event}: hook {'present' if current else 'stale' if entry else 'missing'} in {path}")
    if current or check_only:
        continue
    if entry:
        entry["matcher"] = matcher
    else:
        pre.append({"matcher": matcher, "hooks": [dict(hook, command=cmd)]})
    tmp = real + ".agent-guard.tmp"
    with open(tmp, "w") as fh:
        json.dump(data, fh, indent=2)
        fh.write("\n")
    os.replace(tmp, real)
    print(f"{host} {event}: hook added")
PY
  for f in agent-guard safe-install evidence; do printf '%s -> %s\n' "$bin/$f" "$(readlink -f "$bin/$f" 2>/dev/null || echo missing)"; done
  printf 'pi extension -> %s\n' "$(readlink -f "$HOME/.pi/agent/extensions/agent-guard.ts" 2>/dev/null || echo missing)"
  exit 0
fi
"$here/scripts/safe-install" --link --marker "agent-guard" --check --version "$here/scripts/agent-guard" "$bin/agent-guard"
"$here/scripts/safe-install" --link --marker "safe-install" --check --help "$here/scripts/safe-install" "$bin/safe-install"
"$here/scripts/safe-install" --link --marker "evidence" --check --help "$here/scripts/evidence" "$bin/evidence"
if [ -d "$HOME/.pi/agent/extensions" ]; then
  /bin/ln -sfn -- "$here/adapters/pi/agent-guard.ts" "$HOME/.pi/agent/extensions/agent-guard.ts"
  echo "pi: extension linked"
fi
# Register hooks last, once the binary they call is in place.
python3 - "$check_only" "$bin/agent-guard" <<'PY'
import json, os, sys
check_only, guard = sys.argv[1] == "1", sys.argv[2]
hook = {"type": "command", "command": f"{guard} hook --host HOST", "timeout": 10}
targets = [
    (os.path.expanduser("~/.claude/settings.json"), "Bash|Monitor", "claude", "hooks"),
    (os.path.expanduser("~/.codex/hooks.json"), ".*", "codex", "hooks"),
]
for (path, matcher, host, key), (event, sub) in [(t, e) for t in targets
                                                for e in (("PreToolUse", "hook"), ("PostToolUse", "post-hook"))]:
    real = os.path.realpath(path)
    data = json.load(open(real)) if os.path.exists(real) else {}
    pre = data.setdefault(key, {}).setdefault(event, [])
    cmd = hook["command"].replace("HOST", host).replace(" hook ", f" {sub} ")
    entry = next((e for e in pre if any(h.get("command") == cmd for h in e.get("hooks", []))), None)
    current = entry is not None and entry.get("matcher") == matcher
    print(f"{host} {event}: hook {'present' if current else 'stale' if entry else 'missing'} in {path}")
    if current or check_only:
        continue
    if entry:
        entry["matcher"] = matcher
    else:
        pre.append({"matcher": matcher, "hooks": [dict(hook, command=cmd)]})
    tmp = real + ".agent-guard.tmp"
    with open(tmp, "w") as fh:
        json.dump(data, fh, indent=2)
        fh.write("\n")
    os.replace(tmp, real)
    print(f"{host} {event}: hook added")
PY
