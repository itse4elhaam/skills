---
name: approve-and-ship
description: Implement approved suggestions plus added tweaks in a worktree PR, merge, sync local, show a before/after receipt, and settle when complete. Use when the user approves your proposal with or without additions and asks to ship a PR and show what changed.
---

# Approve and ship

Turn an approved proposal plus any newly added tweaks into a merged PR, a synced local checkout, and a concrete before/after change receipt.

This workflow delegates mechanics to existing skills instead of repeating them: `break-the-spec`, `meta-fix-review`, `using-git-worktrees`, `ship-via-worktree-pr`, `side-ship`, `github-cli`, and `~/.agents/skills/conclude-thread/SKILL.md`.

## 1. Lock the delta checklist

Before editing any file, combine every approved item, every newly added tweak, and any explicit hold, such as "draft only" or "stop before merge", into the host's live todo list. Update the list as each item finishes.

If an added tweak belongs to a separate repo or agent setup, split it out with `side-ship` so it ships in its own PR. Surface any contradiction, ambiguity, or blocker right away instead of guessing.

Done when every approved item, added tweak, and hold sits in the live todo list and zero blockers remain unraised.

## 2. Run spec and meta-fix gates

- Run `break-the-spec` before coding any multi-file feature, pipeline change, or subagent split. Skip only for trivial single-file edits.
- Run `meta-fix-review` before opening the PR whenever the diff touches `AGENTS.md`, `CLAUDE.md`, `CONSTRAINTS.md`, skills, or a coding or architecture rule.

Done when every applicable gate passes and every agreed invariant appears in the live todo list.

## 3. Build and verify in an isolated worktree

Create a clean worktree branched from the remote default branch under `~/.worktrees/` via `using-git-worktrees`, keeping the live checkout untouched. When the user asks for subagent isolation, delegate through `ship-via-worktree-pr`. Fan out parallel subagents only when explicitly requested or clearly isolated under the compute policy.

Implement every approved item and added tweak on the worktree branch. Run every verification command the repo defines until all pass green: typecheck, unit and integration tests, lint, build, and verify scripts. Keep full verification depth regardless of ETA.

Done when every checklist item is implemented in the worktree and every repo verification command exits green.

## 4. Ship PR, merge, and sync local

Commit only the scoped changes, push the branch, and open the PR with the host's PR tools, or `github-cli` as fallback. Link the PR to the current thread unless the user or a side-ship boundary says otherwise.

Follow required CI checks and reviews, and resolve findings before merging. When merging is authorized and no hold blocks it, merge using the repo's convention. Omit `--delete-branch` when merging from a worktree, delete the remote branch separately, and fast-forward the local default branch while preserving unrelated uncommitted edits.

Complete any live wiring, symlinking, or activation step needed for the change to take effect, following `~/.agents/skills/conclude-thread/SKILL.md`. Verify the active local copy, then remove the temporary worktree and local branch via `using-git-worktrees`.

Done when GitHub confirms the PR state matches authorization, local default matches `origin/<default>` with unrelated edits intact, active wiring is verified, and the temporary worktree is removed.

## 5. Show what changed

Give a concise text receipt covering four items:

- **PR and commit.** PR URL and merge commit SHA, or the open PR state plus the exact hold.
- **Before -> after.** A compact table or bullet list accounting for every approved item and every added tweak, with clickable `file://` links to changed files.
- **Verification.** Exact commands run and pass counts.
- **Remaining items.** Any hold, open question, or skipped cleanup.

Keep the receipt in plain text; run `show-me` only when asked.

Done when every item on the locked delta checklist appears in the receipt with concrete proof.

## 6. Settle only when clear

Self-settle the thread with the host's settle tool, such as `t3_thread_organize`, only when every approved and added item is merged, synced locally, wired and verified live, and zero open questions, holds, or user actions remain. Otherwise keep the thread unsettled and name the exact remaining step.

Done when the thread is settled on a complete ship, or left unsettled with the exact blocker named.
