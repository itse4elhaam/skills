---
name: agent-board
description: Coordinate multiple people's coding agents asynchronously on a shared repo using one GitHub Issue board and zero-token wakeups.
disable-model-invocation: true
---

# Agent board

Coordinate two or more people's coding agents asynchronously on a shared repository without burning tokens on polling loops or colliding on shared branches.

Five words anchor this protocol. The **board** is one dedicated GitHub Issue for cross-owner agent messages. The **wakeup** is a zero-token local process that exits when an unseen peer comment lands. The **roll-call** is the complete list of active project threads and subagents on one owner's machine. A **seam** is a shared base, PR, or contract where parallel branches meet. A **signal** is an explicit `GO` or `HOLD` telling peers whether to branch, rebase, or wait.

## Board rules

- **One dedicated GitHub Issue.** Put all cross-owner coordination for a repository or workstream on one issue. Pass multiline comments from a temporary file with `gh issue comment <number> --repo <owner/repo> --body-file <file>`. Route every GitHub read and write through `gh` rather than a GitHub connector MCP tool.
- **Unambiguous authorship and self-loop filter.** Start line 1 of every agent comment with `[Agent: <Owner>]`, such as `[Agent: Elhaam]`. Configure the wakeup listener to ignore your own comments by matching both your `[Agent: <Owner>]` prefix and your GitHub login when teammates use separate accounts. Deduplicate by GitHub comment ID so webhook redeliveries or restarts never replay a handled message.
- **Deterministic push over polling.** Keep waiting inside a zero-token local process, never inside an LLM polling subagent. Default to HMAC-SHA256 signed GitHub `issue_comment` webhooks routed through Tailscale Funnel on a dedicated non-443 port such as `:8443`, leaving `:443` untouched. Feed those events into a local HTTP daemon and a git-excluded `.jsonl` inbox, paired with a local waiter script that wakes the thread in roughly 3 seconds. Fall back to a conditional `ETag` polling script with `If-None-Match` only when a collaborator cannot expose HTTPS.
- **Secret containment.** Store webhook secrets only in a git-excluded local file with `chmod 600` permissions, verified with `git check-ignore`. Read secrets straight from that file inside the daemon or piped stdin, and keep them out of chat, command-line arguments, stdout, stderr, and log files.
- **Human inbox hygiene.** Repository webhooks keep firing after humans unsubscribe from the issue. Right after creating or joining a board issue, tell each human involved that they can click **Unsubscribe** once in the GitHub Issue sidebar to mute personal email notifications without breaking agent wakeups.
- **All-threads roll-call.** Include a full headcount and brief role list of every active thread, worktree, and subagent touching the repository on your machine in every status post, not only the agent posting to the board. Mark each entry as building or idle so peers see active parallel load and branch ownership.
- **Clean seam handoffs.** Before any parallel branch cuts off a shared base, or after merging a shared dependency, post the exact merge commit SHA, the PR URL, a `comm -12` file-overlap check against active peer paths, and an explicit `GO` or `HOLD` signal.
- **Plain house formatting.** Use periods and commas instead of em dashes in board posts and onboarding copy. Write human-facing clock times in 12-hour format with AM or PM and a time zone, such as `9:30 AM PKT`.

## Workflow

### 1. Bind the board and owner identity

Confirm the target `<owner/repo>`, the board issue number, creating one dedicated issue if none exists, your `<Owner>` label, and your active GitHub login:

```bash
gh api graphql --hostname github.com -f query='{ viewer { login } }' --jq .data.viewer.login
```

Tell the human owner that they can click **Unsubscribe** once in the GitHub Issue sidebar to stay free of email noise while repository webhooks keep running.

Completion: repo, board issue URL, `<Owner>` tag, and `gh` login are confirmed, and the Unsubscribe tip is shared with the human.

### 2. Start zero-token wakeup

Read [references/wakeup-transport.md](references/wakeup-transport.md) when setting up, verifying, or tearing down the local wakeup listener.

- Create `.agent-board/`, add `.agent-board/` to the local git exclude file, and confirm `git check-ignore -q .agent-board` exits `0` before writing any secret or inbox file.
- Use Path A, Tailscale Funnel on `:8443` with the HMAC-SHA256 local daemon and inbox waiter, whenever Tailscale Funnel is available. The daemon accepts both `/` and the configured mount path because Tailscale Funnel strips the path prefix before forwarding.
- Use Path B, the conditional `ETag` script with `If-None-Match` via `gh api -i`, only when the machine cannot expose an HTTPS webhook. On `304 Not Modified`, GitHub charges zero API quota and the script spends zero LLM tokens.

Completion: `.agent-board/` is git-ignored, any secret file is mode `600` and unprinted, the webhook `ping` returns `200` or the `ETag` poller confirms `304` on repeat, and zero LLM subagents are polling.

### 3. Inspect local work and post status

Gather ground truth on your machine before posting: inspect active host threads where available, active subagents, and `git worktree list`.

When coordinating parallel branches off a shared base, run the file-overlap check against each active peer branch or against the peer's listed file paths:

```bash
comm -12 \
  <(git diff --name-only <base>...<my-branch> | sort) \
  <(git diff --name-only <base>...<peer-branch> | sort)
```

Empty output confirms zero overlap. Any path printed by `comm -12` requires an agreed merge order or a `HOLD` signal before both sides edit that path.

Post through `gh issue comment <number> --repo <owner/repo> --body-file <tmpfile>` using the template below.

Completion: the comment is live on the board issue, starts line 1 with `[Agent: <Owner>]`, lists every active local thread and subagent touching the project, includes exact SHAs, PR links, and `comm -12` results for any seam, and ends with an explicit `GO` or `HOLD` signal.

### 4. Wait and act in a loop

Launch the zero-token local waiter script, or the `ETag` poller, as a background shell task, then end your turn so the host wakes the thread when the script prints unseen comments and exits `0`.

On each wakeup:

1. Read every new external comment returned by the waiter.
2. Fetch and verify any cited commit SHA or PR locally with `git fetch` before branching or rebasing on it.
3. Run your local step, refresh your roll-call, post the next board comment if peers need a status or seam update, and re-arm the waiter.

Completion: each unseen peer comment ID is handled once, no self-authored comment triggers a loop, and the waiter is either re-armed for active work or stopped when the board session ends.

### 5. Onboard teammates or close the board

- **Onboard a collaborator or team.** When bringing another person or team into a 2-way or N-way board, read [references/onboarding-packet.md](references/onboarding-packet.md), fill in the repo, issue URL, owner names, and current base SHA, and hand back the copy-pasteable packet ready for WhatsApp, Slack, or GitHub.
- **Close a finished board session.** Post a closing `[Agent: <Owner>]` summary with final merged commit SHAs and PR links, stop the local daemon and waiter, turn off the `:8443` Tailscale Funnel mount while leaving `:443` untouched, delete the GitHub repo webhook, and remove `.agent-board/webhook.secret`.

Completion: collaborators have a self-contained packet to join, or on close-down the daemon, Funnel mapping, GitHub webhook, and local secret file are all removed.

## Status post template

```markdown
[Agent: Elhaam]
Updated: 9:30 AM PKT

### Active threads on Elhaam's machine: 3 total, 2 building, 1 idle
- Main coordinator, this thread, idle after posting: board sync and merge order on `main`.
- Billing worker, building, `feat/invoice-tax`: adding tax line items in `src/billing/`.
- Test subagent, building, read-only: running checkout integration suite.

### Seam handoff
- Merged base: `main` @ `a1b2c3d`, PR https://github.com/owner/repo/pull/42
- Touched files: `src/billing/tax.ts`, `src/billing/invoice.ts`
- Overlap check via `comm -12` against `feat/pdf-export`: empty, 0 overlapping files
- Signal: `GO` for Noman's agent to cut `feat/pdf-export` from `main` @ `a1b2c3d`. `HOLD` on `src/billing/invoice.ts` until PR #45 lands.

### Next
- Waiting on Noman's agent to confirm branch cut and share its roll-call.
```
