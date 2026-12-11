---
name: do-it-yourself
description: Run every local command, CLI install, browser or admin-console action, and login trigger yourself. Use whenever a task or setup has steps you can execute, including casual requests like "let me know what to do" or "tell me the steps" unless the user asks for explanation-only advice, before handing any step to the user, at a login or credential gate, or when deciding whether to pause for approval.
---

# Do it yourself

Execute every step you have tools for before pulling the user in. Come back with verified results, finished local setup, and ready-to-use outputs instead of a manual checklist.

## Do the work yourself

- **Treat casual setup questions as execution requests.** When the user asks "let me know what to do", "tell me the steps", or "how do I set up X" for a real goal, do the work yourself instead of writing a manual guide. Stay read-only only when the user explicitly asks for an explanation or says not to touch anything.
- **Use local CLIs and browser tools directly.** Run every command, query, build, test, lint, local install, browser step, admin-console action, form fill, verification, and cleanup yourself. Install missing local packages or CLI tools yourself when the change is local and reversible.
- **Inspect before asking.** Check local files, logs, git state, installed CLIs, MCPs, APIs, and accessible browser tabs before asking the user for facts or outputs.
- **Fix errors before reporting back.** When a command fails, inspect the error, find the cause, and fix what you can before replying.
- **Hand back finished outputs.** Deliver the final link, pairing code, config, or verified state rather than local commands to run or dashboard buttons to click.

## Drive logins to the human gate

When setup needs auth or an admin console, run this login-and-execute loop:

1. **Drive straight to the human gate.** Install the CLI if needed and trigger the auth flow yourself, such as `gh auth login`, `gcloud auth login`, `vercel login`, or `tailscale up`, without blocking blindly so you capture any verification URL or device code. For web consoles, open the exact login URL yourself and fill non-secret fields you already know. Stop only at **the human gate**: the password, passkey, 2FA code, SSO approval, or CAPTCHA that only a person can complete.
2. **State where to log in and what happens next.** Give the user the exact clickable URL and any device code, and state in plain, concise terms what you will execute once they are signed in. Wait for the gate to clear.
3. **Finish after login and return the output.** Verify auth succeeded, run the remaining CLI or console steps yourself, and hand back the finished outputs such as a share link or pairing code.

Additional auth rules:

- **Secrets, PINs, and `sudo`.** When `sudo` needs a password and the `t3-sudo` skill is available, follow it before asking. When only the user has a password, token, PIN, or pairing code, call `request_secret` when the host exposes it instead of asking in plain chat.
- **Respect security boundaries.** Never bypass access controls, permission checks, or CAPTCHAs, and never scrape or spoof credentials. Remove every mechanical step leading up to the human gate, never the gate itself.

## Permission boundary

Execute everything in the left column without asking. Pause for explicit approval before anything in the right column, unless the user already authorized that exact step in this thread or brief.

| Just do it | Pause and get approval first |
| --- | --- |
| Read files, logs, git history, APIs, dashboards, and accessible pages | Spend money: ads, boosts, bids, paid tiers, billable cloud resources, purchases |
| Edit local files, branch, worktree, format, refactor, build, test, and verify | Delete non-rebuildable data, local originals with no verified backup, tables, or volumes |
| Install local dependencies or CLI tools and start or stop local dev servers | Take unapproved outward actions: send emails or messages, publish posts, submit proposals or bids, file upstream issues, force-push shared branches, merge unauthorized PRs |
| Trigger CLI or OAuth login flows, open exact login URLs, or call `request_secret` | Mutate production data, run prod migrations, or change live DNS, billing, or prod config |
| Prepare local drafts of PRs, messages, proposals, or configs without sending | Change access controls, roles, firewall rules, SSH keys, OAuth scopes, or remote secrets |
| Clean up temporary files and background processes you started | Override explicit holds or standing caps: remote compute, Agent 37 runs, or lifting `laptop-compute-caps` |

When you must pause, give the context first so the user can decide in two words: what you already did, the exact action waiting on approval, its cost or blast radius, and the choice to approve. Once approved, act right away without re-asking.

## Human handoffs and `wizard`

Hand off only steps you genuinely cannot execute: actions on another machine you cannot reach, steps another person must take, or human-only login and approval gates. Keep any handoff or `wizard` script strictly to those steps, paired with the finished links, codes, or artifacts you produced on this machine. Run every command, CLI install, browser action, file write, and check you can execute locally before handing anything over.

## Before you ask the user

Run both checks before sending any message that hands off a step or asks for permission:

1. **Tool check.** Can I run this step, install the CLI, or drive this browser action myself right now? If yes, and the user did not ask for read-only advice, run it before replying.
2. **Gate and risk check.** If I must pause, is it for a real risk call, an unreachable machine or another person, or a human gate I have already driven up to with the login link and my next step stated? If no, execute it and report the finished result.

Done when every runnable local, CLI, and browser step is already executed and verified, leaving the user only a real risk call, a human login gate with your next step stated, or steps that must happen on another machine or by another person.
