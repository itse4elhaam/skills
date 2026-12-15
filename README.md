<p align="center"><img src="assets/skills-logo.svg" width="128" alt="skills logo"></p>

# Skills

AI agent skills for code review, Git workflows, documentation, and structured data access. These skills are designed for [OpenCode](https://opencode.ai) and other AI coding agents that support the skills specification.

> **Installed automatically** by [`dev-setup/runs/skills.sh`](https://github.com/itse4elhaam/dotfiles/blob/main/dev-setup/runs/skills.sh) in [itse4elhaam/dotfiles](https://github.com/itse4elhaam/dotfiles) — it clones this repo to `~/workspace/coding/skills` and symlinks each skill into `~/.agents/skills/`.

## Skills

| Skill | Description |
|---|---|
| **uninterrupted-work** | Protect the active desktop during testing and verification. Use only the sidebar browser for T3 Code UI work. |
| **show-agent-flow** | Audit a codebase or agent setup's entry files, rules, skills, hooks, and prose routing. Maps the routing state machine as a state chart and reports dead routes, conflicting triggers, missing fallbacks, loops, and contradictions. |
| **find-culprit** | Trace one agent decision (a rejected item, a label, a sentence, a tool or model choice, a skipped step) back to what in the system caused it. Returns a causal chain with `path:line@sha` evidence that separates instructions, code, data and model discretion, lists masked causes and instruction conflicts, and names the smallest verified change that would flip the decision. |
| **council** | Convene available reviewers to independently challenge the work, verify findings, and re-review fixes. |
| **debate** | Debate an architectural or other costly-to-reverse decision so the agent does not just agree. Lays out the real options with sourced positions from named practitioners, argues against your favourite with evidence, moves an objection only on a new fact or argument, and says plainly when your option survives. Ends when you decide. |
| **check-windows-and-doors** | Map what an application exposes to outside callers, by product feature. Inspect the sections you choose within a stated time, and give each opening a verdict of closed, open, or can't tell, with a break-in story for every finding. |
| **elhaam-persona** | Progressive-disclosure pointer to Elhaam's local persona (`~/.agents/persona/PERSONA.md` and its `facets/` index) so any agent or harness reads his taste, workflow, and decision rules whenever relevant. |
| **elhaam-review** | Reviews code the way Elhaam does: every hunk earns its place, fits the codebase, reads like English, treats server exports as public endpoints, carries tests that earn their place, and fixes the cause once. Ends with a verdict that accounts for every lens, in whatever format you ask for. |
| **hybrid-skill** | Improve a skill by moving its repeatable process into a script and keeping only the judgment in the skill, using a tick command that returns just-in-time context when the process has phases or waits. Benchmarks the old and new versions head to head with isolated headless runs, and keeps the hybrid only when its pass rate holds and it is faster or cheaper. |
| **offend-and-defend** | Be defensive about the world and offensive about your own assumptions. On critical code, proposes the invariants that business rules make impossible, gets your yes on each, and guards them with database constraints and assertions. Its review half suggests missing invariants without blocking. |
| **static-pr-dry-run** | Bounded static pre-ship review of a PR or diff. Builds a traceable obligation ledger, source-traces each case, reports exact ledger counts, exposes runtime gaps, and returns `SHIP`, `SHIP AFTER CHECKS`, or `DO NOT SHIP`. |
| **copywriting** | Write website and product copy (headlines, sublines, CTAs, bios, testimonials, microcopy) from a fact sheet, as options across distinct angles, then pick one with reasons. Includes the warm-turn rule for playful lines that stay true. Pairs with unslop. |
| **pr-review-dossier** | Read-only investigation of GitHub PR review feedback. Fetches review threads via GraphQL and produces an evidence-backed HTML dossier with a recommended decision or way ahead. |
| **posting-pr-review-comments** | Publish inline review comments to a GitHub PR as a single batched review. Write-side counterpart to read-only review skills. OpenCode config provides defense-in-depth via `ask` gates on `gh api` and `gh pr` mutations — see [opencode.json](https://github.com/itse4elhaam/dotfiles/blob/main/.config/opencode/opencode.json) `permission.bash`. The current-turn user directive is the primary authorization, not the permission prompt. |
| **local-change-review** | Review uncommitted local changes by grouping related hunks into small, intentional commits. |
| **using-git-worktrees** | Create or move Git worktrees only after the user confirms the location. Defaults to `/home/elhaam/workspace/coding/bluum/worktrees/` and preserves uncommitted changes during moves. |
| **conflict-rebase-resolution** | Merge or rebase by gathering a holistic view of conflicts, then resolving them safely. |
| **readable-html-dossier** | Visual-first HTML reports: the answer up front, a diagram or table for every point, captions instead of essays, evidence one click away. |
| **postplan-html-default** | Default HTML reports, reviews, plans, dossiers, comparisons, and visual write-ups to full-browser Postplan pages (`editorial-html` + `html-communication`) instead of T3 Code inline `html_render`, while keeping flow explanations in inline Mermaid `stateDiagram-v2` and pre-rendering hand-drawn Mermaid SVGs for Postplan. |
| **show-me** | Default flow, state-machine, and workflow explanations to inline Markdown Mermaid `stateDiagram-v2` instead of HTML; style explicit inline T3 Code HTML Mermaid renders with Mermaid v11 `look: 'handDrawn'` (Excalidraw style) and route full HTML write-ups to `postplan-html-default`. |
| **html-taste** | Legacy HTML composition notes (manual-only; superseded by `impeccable` for non-Postplan, non-TrueDevs HTML design). |
| **editorial-html** | Warm paper editorial-app visual system for Postplan pages (`html-communication`, default via `postplan-html-default`). Non-Postplan HTML design routes to `impeccable`. |
| **explainer-video** | Create voiced 1080p motion-graphics explainer videos from articles, reports, Postplans, or dossiers, with beat-synced visuals and captions, mastered neural narration, stills QA, and Colab GPU or capped local rendering. |
| **visual-grilling** | Draw each round of a grilling session as a board rendered inline in T3 Code. Every question gets a card with its context drawn, the options side by side, and a name for each option that you can say aloud. Reads dictated answers by sound and shows what it heard on the next board. |
| **html-feedback** | Keep feedback on HTML artifacts inside the document, on a path the current agent is verified to read. |
| **html-read-aloud** | Add in-browser narration and synchronized scrolling to standalone HTML documents via the Web Speech API — block-by-block reading, active-block highlighting, voice/rate controls, progress persistence. Works from `file://` with no server, framework, or external dependency. Composes with readable-html-dossier. |
| **understand-code-like-an-owner** | Explain code to someone who did not write it — an ownership-grade data-flow narrative anchored on a small dataset traced from the user's eyes into the app, in the reader's product language. Phase A of bug-explainer; standalone for onboarding and code walkthroughs. |
| **bug-explainer** | Explain a bug found by an agent to the human who owns the product but did not write the code — symptom-first, plain-language report anchored on a small dataset traced from the user's eyes to where the issue is, with impact & severity proposal, mechanism vs trigger, fix end state, and evidence appendix. |
| **document-ux** | Compare actual UI against the selected design with matched before/after screenshots, or record and annotate a short interaction video when behavior must be shown. |
| **diagnosing-bugs** | Diagnose bugs through a symptom-specific feedback loop, with a separate incident-evidence route for intermittent failures, recovery and unverified causes. |
| **missed-asks** | Read-only audit of linked conversations against delivered work. Reports only forgotten, partial or unverified requests, preserving corrections and explicit deferrals. |
| **thread-title** | Check the current title on follow-up user prompts and update it when the active work changes. |
| **logging-and-monitoring** | Leave durable, bounded diagnostic evidence when implementing runtime behavior so an agent can trace a later failure without reproducing it. |
| **implementation-ownership** | Decision-oriented ownership review of an agent-implemented change: the problem it solves, why this approach, its assumptions, failure modes and detection signals, and the smallest safe rollback — ending in one approval recommendation at a named understanding level. The approval review; complements understand-code-like-an-owner's explanation. |
| **doc-map** | Maintain a branch-aware DOC_MAP.html registry with document summaries, reading metadata, and persistent read status. |
| **github-graphql-first** | Fetch structured GitHub data — PRs, reviews, review threads, comments, project items, timelines — using `gh api graphql`. |
| **linear-issue-recon** | Pull full context from a Linear issue (description, comments, linked issues and PRs), explore the codebase, and produce an HTML dossier with a way-ahead recommendation. |
| **upload-to-drive** | Upload to Google Drive with `rclone` instead of the MCP, and free local space by deleting only copies verified on Drive, after the user confirms. |
| **loom-twg** | Use the installed Atlassian TWG CLI (`twg`) for Loom lookups, transcripts, spaces, uploads, and Rovo `CREDITS_EXHAUSTED` fallback handling. |
| **subagent-retry** | Recover stuck or incomplete subagent work — extract output, assess completeness, then finish the remainder or fire a follow-up agent. User-invoked. |
| **subagent-first** | Default execution mode. Decompose multi-part, parallelizable, research-and-implementation, cross-source, mechanical, tight-deadline, and mid-chat side-ask prompts into parallel subagents before acting, and route each to the model that fits it (Codex Sol for mechanical work, Claude Opus for engineering judgment, Gemini Neon for visual taste). Protects research depth under clock pressure and defines when to stay single-context. |
| **do-it-yourself** | Run every local command, CLI install, browser or admin-console action, and login trigger yourself instead of writing a manual checklist, even on casual "what steps are required" setup requests. Drives auth to the human gate with the login URL and next move stated, finishes the rest after login, and hands off only real risk calls or steps on another machine. |
| **ship-via-worktree-pr** | Hand a task to a subagent in an isolated worktree that ships it as a PR and merges it when the user has authorized merging, then fast-forward local refs and bring the merged change into the current branch. |
| **no-solo-ci** | Keep lint, typecheck, test, and build checks local on solo repositories instead of adding GitHub Actions or other cloud CI. Checks distinct human authors via `git shortlog -sne --all` and allows cloud CI only on multi-author repos or on explicit per-repo override. |

## Installing from this repo

Install individual skills via `npx skills`:

```bash
npx skills add itse4elhaam/skills@elhaam-review --global --all --yes
npx skills add itse4elhaam/skills@local-change-review --global --all --yes
```

Or install all skills at once:

```bash
npx skills add itse4elhaam/skills --global --all --yes
```

## Adding a new skill

1. Create a new directory: `mkdir -p <skill-name>`
2. Add `SKILL.md` with [frontmatter](https://github.com/mattpocock/skills). Model-invoked skills keep a trigger-oriented `description`. On runtimes that support user-only invocation, user-invoked skills set `disable-model-invocation: true`; OpenCode ignores that extension, so use its skill permissions when the distinction must be enforced there.
3. Commit the skill. The pre-commit hook runs `scripts/sync-skills.sh`, which prunes cyclic symlinks (`ELOOP`) in `~/.agents/skills/`, symlinks each top-level directory containing `SKILL.md` from the primary repo checkout into `~/.agents/skills/` (repairing any worktree symlinks while preserving unrelated entries), and builds validated per-skill symlink farms in `~/.claude/skills/` and `~/.gemini/config/skills/` (migrating directory-level alias symlinks to real directories so installers like Composio CLI cannot self-clobber `~/.agents/skills/` into an `ELOOP` cycle).

Enable the hook once per clone:

```bash
git config --local core.hooksPath .githooks
```

To sync automatically whenever `~/.agents/skills/` changes (including third-party installs) and once on login, install the systemd user units from the primary checkout:

```bash
mkdir -p ~/.config/systemd/user
ln -sfn "$HOME/workspace/coding/skills/scripts/systemd/skills-sync.path" ~/.config/systemd/user/skills-sync.path
ln -sfn "$HOME/workspace/coding/skills/scripts/systemd/skills-sync.service" ~/.config/systemd/user/skills-sync.service
systemctl --user daemon-reload
systemctl --user enable --now skills-sync.path
systemctl --user enable skills-sync.service
systemctl --user start skills-sync.service
```

Note: T3 Code projects opened directly at `$HOME` still scan `<cwd>/.agents/skills` without the validated farm in between; an upstream `t3_feedback` bug has been filed so `discoverAntigravitySkills` skips non-`ENOENT` errors per entry.

To sync manually: `./scripts/sync-skills.sh`. In Antigravity, invoke user-only (`disable-model-invocation: true`) skills explicitly via `/<skill-name>`.
