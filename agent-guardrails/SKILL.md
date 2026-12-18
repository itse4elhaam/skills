---
name: agent-guardrails
description: Pre-execution guard that refuses high-blast-radius shell commands for every agent host (Claude Code, Codex, OpenCode, pi), plus `safe-install` for verified binary swaps. Use when a command is blocked by agent-guard, when adding or changing a guarded command, or before installing or replacing a binary or guard.
---

# Agent guardrails

`agent-guard` checks every shell command an agent is about to run and refuses the ones that destroy other threads' work. Claude Code and Codex call it from a PreToolUse hook, OpenCode and pi from a plugin. The rules and their messages live in [`rules.json`](rules.json), the only place to change them.

## When a command is blocked

The refusal says which rule fired, why, and what to do instead. Do the "Instead". Do not retry, rephrase, or route around the block, for example through a script file, another shell, or a variable.

Overridable rules print an override: prefix the command with `AGENT_GUARD_CONFIRMED=<rule id>`. Add it only after Elhaam explicitly says yes to that exact action in the conversation. The colab rules have no override. Their sanctioned path is `colab-gate release ... --user-confirmed`, on the same condition.

## What is blocked

| Rule | Blocks |
|---|---|
| `colab-stop` | `colab stop`, and any `colab ... --all` |
| `colab-raw` | colab-cli reached behind the guard (`python -m colab_cli`, `uvx --from google-colab-cli`) |
| `colab-gate-stop` | `colab-gate release --stop` without `--user-confirmed`; `release --all` always |
| `capped-systemctl` | `systemctl stop/kill/restart/...` on `capped-*` units |
| `kill-render` | `kill` on a PID that is a render or sits in a `capped-*` scope; `pkill`/`killall` or `kill $(pgrep ...)` on render names; `kill -1` |
| `rm-protected` | recursive or glob `rm`, and `find -delete`/`-exec rm`, under or above `~/Videos`, `~/workspace/content`, `~/.t3`, the Drive mounts |
| `drive-delete` | `rclone purge/delete/deletefile/rmdirs/cleanup` |
| `t3-state-db` | writes to `~/.t3/userdata/state*.sqlite` and `server-owner.sqlite`. Use `sqlite3 -readonly` |
| `colab-only-render` | delegated to `colab-gate local-ok`, which owns those patterns |
| `credential-retry` | a second `sudo -S` / `sshpass` attempt against a host after one failed, until a secret file newer than the failure exists. Get a fresh one through `request_secret` (delivery: file) |

It reads commands the way the shell does: through `&&`, `;`, pipes, `$(...)`, `bash -c`, `eval`, heredocs fed to a shell, wrappers such as `sudo`/`timeout`/`env`, `cd` earlier in the line, and `~`/`$HOME`. Quoted text such as commit messages and `echo` arguments is not a command and passes.

## After a command runs

A PostToolUse hook (`agent-guard post-hook`) does two things:

- It records failed password attempts, which feeds `credential-retry`.
- When an agent lists processes (`ps`, `pgrep`, `top`, `systemctl ... capped`), it adds a reminder to use `machine-truth`. That reminder appears at most once every 10 minutes per session.

## Evidence for claims about live state

`evidence -- <command>` (or `evidence -c '<shell string>'`) runs the command and passes its output through. It also saves the command, a timestamp, the exit code and the output to the session scratchpad, or to `$EVIDENCE_DIR`. Cite the printed path next to any claim about what is running, frozen or held.

## Installing or replacing a binary

Never install with plain `mv`/`cp`. Agent shells used to inherit `mv -i`, which waits silently for an answer and leaves the old binary in place. Use:

```bash
safe-install --link --marker colab-guard --check --help SRC ~/.local/bin/colab   # symlink installs
safe-install --marker my-tool --check --version SRC DEST                          # copy installs
```

It swaps atomically, checks the sha256, the marker and the check command, and puts the old file back on failure. Rely on the new binary only after it prints `verified:`.

## Changing rules

Edit `rules.json`. A new kind of check needs a function in `scripts/agent-guard` (`CHECKS`). Add block and allow cases to `tests/test_agent_guard.py`, then run `python3 -m unittest discover -s agent-guardrails/tests`. The tests use a fake `/proc` (`AGENT_GUARD_PROC`) and a mock `colab-gate`, never live processes. Try a single command with `agent-guard check -- '<command>'` (exit 2 = blocked). Blocks and overrides are logged to `~/.local/state/agent-guard/events.jsonl`. If the checker itself errors, the hook allows the command and logs `error`.

## Install

`agent-guardrails/install.sh` links `agent-guard`, `safe-install` and `evidence` into `~/.local/bin`, links the pi extension, and registers the PreToolUse and PostToolUse hooks in `~/.claude/settings.json` (Bash and Monitor, which also runs shell commands) and `~/.codex/hooks.json` (T3's `~/.codex-elhaam/hooks.json` links there). OpenCode's plugin is committed in dotfiles at `.config/opencode/plugins/agent-guard.ts`. `install.sh --check` reports without changing anything. Hosts load hooks at session start, so sessions that are already open are not covered until they restart.
