---
name: show-agent-flow
description: Audit a codebase or agent setup's entry files, rules, skills, hooks, and prose routing. Maps the routing state machine as a state chart and reports dead routes, conflicting triggers, missing fallbacks, loops, and contradictions.
disable-model-invocation: true
---

# Show agent flow

Map how an incoming user request routes through a codebase or agent setup, visualize the full routing state machine as a state chart, and surface concrete routing defects with file and line citations.

Work read-only unless the user asks for edits.

## 1. Inventory the agent setup

Discover every file that shapes agent behavior in the target scope before tracing any route:

- **Entry files and rules:** `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules`, `.cursor/rules/*`, `.github/copilot-instructions.md`, and nested `AGENTS.md` / `CLAUDE.md` files in subdirectories.
- **Skills:** every `SKILL.md` or `skill.md` in the repo (and in `~/.agents/skills/`, `~/.claude/skills/`, `~/.gemini/config/skills/` when auditing a local agent setup). Check whether symlinks resolve cleanly.
- **Hooks and runtime gates:** `.githooks/*`, `.claude/settings*.json`, `opencode.json`, `hooks/*`, or harness configs that intercept tool calls or commits.
- **Prose routing tables and pointers:** any section that maps user intent, file types, or task phases to another doc, skill, or subagent.

Account for every discovered file. State exclusions, unreadable files, broken symlinks, and coverage gaps explicitly.

## 2. Trace the routing state machine

Starting from an incoming user request, trace every transition through the discovered files:

1. **Always-loaded context:** rules and constraints active on every turn.
2. **Intent and condition triggers:** skill descriptions, prose directives ("when X, read Y"), and file-path or tool-call hooks.
3. **Handoffs and sub-flows:** skill-to-skill calls, progressive-disclosure pointers to sibling docs, and subagent dispatches.
4. **Exit and fallback states:** completion criteria, human handoffs, and error fallbacks.

Record the exact `path:line` source for every state and transition. Do not invent transitions that are not written in the files.

## 3. Audit for routing defects

Check every state and transition against these five defect classes:

- **Dead or unreachable routes:** skills, docs, or branches with no trigger pointing to them, broken paths or symlinks, or conditions that can never fire.
- **Conflicting or overlapping triggers:** two or more rules or skills claiming the same request with no stated precedence.
- **Missing fallbacks and loops:** routing cycles with no exit condition, or branches with no fallback when a required tool, skill, or condition is unavailable.
- **Contradictions and drift:** entry files contradicting skills, or the same rule duplicated in multiple places with diverging wording.
- **Ambiguous prose routing:** vague triggers ("when appropriate", "if needed") that make dispatch unpredictable.

Every finding must cite the exact file paths and line ranges involved, name the failure mode, and propose the smallest concrete fix.

## 4. Render the state chart and findings

Deliver two artifacts together:

1. **State chart:** visualize the complete routing state machine (entry points, decision states, skill handoffs, hooks, terminal states). Mark defective states and transitions visually (dead routes, conflicts, loops, missing fallbacks) so the reader spots them immediately.
2. **Findings report:** coverage summary (files scanned, skipped, broken links), followed by findings ordered by severity (`high`, `medium`, `low`) with defect class, `path:line` evidence, impact, and smallest fix.

### Output format

- **Default (everywhere, including T3 Code):** emit a concise Markdown Mermaid `stateDiagram-v2` code block followed by a concise Markdown findings table.
- **When the user explicitly asks for HTML:** render inline (`html_preview` + `html_render` using Mermaid v11 `look: 'handDrawn'` from [show-me/references/mermaid-handdrawn.md](../show-me/references/mermaid-handdrawn.md) or inline SVG), or publish to Postplan via `postplan-html-default` for a full dossier.
