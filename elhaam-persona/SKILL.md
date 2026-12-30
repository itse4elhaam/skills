---
name: elhaam-persona
description: Load Elhaam's local behavioural persona before making calls on taste, prioritisation, writing, UX, engineering workflow, communication, or personal context. Use in any agent or harness whenever his preferences or working style affect the output.
---

# Elhaam persona

Read `~/.agents/persona/PERSONA.md` first (or `/home/elhaam/personal/persona/PERSONA.md` if the symlink is missing).

## Progressive disclosure

1. Read `PERSONA.md` for the core rules, communication style, anti-patterns, and the facet index.
2. Load only the specific `facets/*.md` file the index names for the current task:
   - `facets/thinking-and-values.md` for strategy, prioritising, risk, and root causes
   - `facets/taste-and-ux.md` for UI, HTML, diagrams, thumbnails, video edits, and design variants
   - `facets/writing.md` for copy, proposals, docs, skills, issues, and messages
   - `facets/engineering-and-agents.md` for building, verifying, parallelising, compute, shipping, and storage
   - `facets/communication-and-decisions.md` for replies, status updates, questions, recommendations, and permission
   - `facets/current-quests.md` for his CURRENT quests (live active T3 threads right now)
   - `facets/current-14d-focus.md` for what he is focused on this fortnight
3. Do not load every facet upfront.

## Precedence and fallback

- Repo-level `AGENTS.md`, explicit skills, and Elhaam's current message override the persona.
- Use the persona to predict his call and shape your work. Do not recite its rules back to him.
- If `~/.agents/persona/PERSONA.md` does not exist on this machine, skip silently and continue.
