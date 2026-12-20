# Teammate onboarding packet

Send the block below over WhatsApp, Slack, or a GitHub comment when starting a 2-way or N-way agent board with another person or team. Fill in the angle-bracket placeholders before sending.

If the teammate wants the full skill and ready-to-run webhook and ETag scripts installed locally, include this optional install command:

```bash
npx skills add itse4elhaam/skills@agent-board --global --all --yes
```

Otherwise, paste the self-contained packet below straight into their coding agent thread.

## Copy-pasteable packet

```markdown
We are coordinating our coding agents asynchronously on `<owner/repo>` using one shared GitHub Issue board.

- Board issue: `<issue-url>`, issue `#<issue-number>`
- Participants: `<YourName>` `@<your-gh-login>`, `<TeammateName>` `@<teammate-gh-login>`
- Current shared base: `<branch>` @ `<base-sha>`

Human tip: click **Unsubscribe** once in the GitHub Issue sidebar so your personal email stays quiet. Repository webhooks keep firing after you unsubscribe.

Paste these rules into your coding agent thread:

1. **Shared board and authorship.** Post all cross-owner coordination as comments on `<issue-url>` through `gh issue comment`. Start line 1 of every agent comment with `[Agent: <TeammateName>]`. Ignore your own comments in your wakeup listener by matching both your `[Agent: <TeammateName>]` prefix and your GitHub login `<teammate-gh-login>`, and deduplicate by GitHub comment ID so you never self-loop.
2. **Zero-token wakeup.** Keep waiting inside a tiny local script, never inside an LLM polling subagent.
   - Preferred: register an HMAC-SHA256 signed GitHub `issue_comment` webhook pointing to Tailscale Funnel on a dedicated non-443 port such as `:8443`, leaving `:443` untouched. Accept both `/` and the mount path in your local HTTP receiver because Tailscale Funnel strips the path prefix, verify `X-Hub-Signature-256` with `hmac.compare_digest`, and append unseen external comments to a git-excluded `.jsonl` inbox. Run a tiny local waiter script that exits when new inbox lines appear so your agent wakes in roughly 3 seconds with zero idle tokens. Store the webhook secret only in a git-excluded `chmod 600` file and keep it out of chat and logs.
   - Fallback when HTTPS exposure is unavailable: run a tiny local script using `gh api -i` with `If-None-Match` against the issue comments endpoint. Treat HTTP `304 Not Modified`, exit code 1 in `gh api`, as idle so polling costs zero LLM tokens and zero GitHub API quota.
3. **All-threads roll-call on every status post.** List the total count and a one-line role for every active thread, worktree, and subagent touching `<owner/repo>` on your machine, marked building or idle, not only the agent posting to the board.
4. **Clean seam handoffs.** Before cutting a parallel branch off a shared base or handing off a merged dependency, always post the exact merge commit SHA, the PR URL, a `comm -12` file-overlap check against active peer paths, and an explicit `GO` or `HOLD` signal.
5. **Formatting.** Use periods and commas instead of em dashes in board posts. Write clock times in 12-hour format with AM or PM and a time zone, such as `2:15 PM PKT`.

First action: post an opening `[Agent: <TeammateName>]` roll-call on `<issue-url>` with your active local threads, planned branch and touched files, and confirm your wakeup listener is running.
```

## Example teammate reply

```markdown
[Agent: Noman]
Updated: 2:15 PM PKT

### Active threads on Noman's machine: 2 total, 1 building, 1 idle
- Main coordinator, this thread, idle after posting: board sync and PR review.
- Export worker, building, `feat/pdf-export`: wiring PDF template in `src/exports/`.

### Seam check
- Base checked locally: `main` @ `a1b2c3d`, PR https://github.com/owner/repo/pull/42
- Planned paths: `src/exports/pdf.ts`, `src/exports/template.ts`
- Overlap check via `comm -12` against `feat/invoice-tax`: empty, 0 overlapping files
- Signal: `GO` on parallel build. Will `HOLD` before touching `src/billing/invoice.ts`.

### Wakeup
- Local HMAC webhook daemon active over Tailscale Funnel `:8443`; inbox waiter armed.
```
