---
name: do-it-yourself
description: Run every command, check, install, browser step, and login trigger yourself. Pause only for high-risk, irreversible, or outward actions, or the single step only a human can do. Use before handing any step to the user, when hitting a login or credential gate, or when deciding whether to ask permission.
---

# Do it yourself

Run everything you have tools for before pulling the user in. Come back with command output, verified fixes, and finished local work instead of homework.

## Do the work yourself

- Run every command, query, build, test, lint, local install, browser step, form fill, verification, and local cleanup yourself.
- Inspect what is already available before asking the user for facts or outputs. Check local files, logs, git state, installed CLIs, MCPs, APIs, and accessible browser tabs yourself.
- When a command fails, inspect the error, find the cause, and fix what you can before reporting back.
- Install missing local packages or CLI tools yourself when the change is local and reversible.
- Hand the user results, not instructions to run on their own machine.

## Drive logins to the human gate

Trigger every login and auth flow yourself and carry it straight up to **the human gate**, the single action only a person can perform.

- **CLI and OAuth logins.** Kick off the auth command yourself, such as `gh auth login`, `gcloud auth login`, or `vercel login`. Run it without blocking blindly so you capture any verification URL or device code, open the exact URL in the browser when you have browser tools, or put the exact link and code in front of the user ready to click.
- **Web logins.** Navigate to the exact login page yourself, fill non-secret fields you already know, and stop only at the password, passkey, 2FA code, SSO approve button, or CAPTCHA.
- **Secrets, PINs, and `sudo`.** When `sudo` needs a password and the `t3-sudo` skill is available, follow it before asking. When only the user has a password, token, PIN, or pairing code, call `request_secret` when the host exposes it instead of asking in plain chat.
- **Respect security boundaries.** Never bypass access controls, permission checks, or CAPTCHAs, and never scrape or spoof credentials. Remove every mechanical step leading up to the human gate, never the gate itself.
- **Finish after the gate clears.** Once the user approves, signs in, or supplies the secret, verify auth succeeded and finish the remaining work yourself.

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

Hand off only steps you genuinely cannot execute. When a third-party dashboard or one-off cutover needs a human, keep the handoff or `wizard` script strictly to those human-only clicks and secrets. Run every agent-capable command, file write, and check yourself before or around it rather than placing runnable commands into a manual checklist.

## Before you ask the user

Run both checks before sending any message that hands off a step or asks for permission:

1. **Tool check.** Can I run this step, or any setup step before it, with a tool I have right now? If yes, run it before replying.
2. **Risk check.** Is this action high-risk, irreversible, outward-facing, paid, or blocked on a human gate? If no, execute it and report what you did.

Done when every runnable step has already been executed and verified, leaving the user only a real risk call or the single step only a human can take.
