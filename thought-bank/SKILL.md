---
name: thought-bank
description: Persistent store for raw thoughts and covered content topics across threads. Use before any content interview to prevent duplicate topics, when saving raw thoughts or session logs, or when setting up content storage for a person or team.
---

# Thought bank

Keep a persistent **bank** of raw thoughts and a **ledger** of covered topics so new threads build on earlier thinking instead of repeating it.

## Bank layout

```text
<bank>/
├── index.md                   # dedup ledger of every covered topic and take
├── sessions/
│   └── YYYY-MM-DD-<slug>.md   # verbatim raw thoughts captured during a session
└── handoffs/
    └── YYYY-MM-DD-<slug>.md   # raw-thought briefs packaged for a content team
```

## 1. Locate or initialize the bank

Run this check before any interview or thought capture. Do not start interviewing until a writable bank exists.

Look for an existing bank in this order:
1. A configured path in `.thought-bank.json` (key `"path"`), `AGENTS.md`, or `CLAUDE.md`.
2. A `thought-bank/` directory in the current workspace or at `~/thought-bank/`.
3. A notes folder, content repo, or Obsidian vault the user already mentioned.

If no bank exists, ask the user one short question to pick a permanent home:
- `thought-bank/` inside the current git repo, best for a team sharing one workspace.
- A synced personal folder such as `~/thought-bank/` or an Obsidian vault, best for one person working across repos.

Once the user picks a location:
1. Create `<bank>/sessions/` and `<bank>/handoffs/`.
2. Write `.thought-bank.json` at the workspace root with `{"path": "<resolved-path>"}` when the bank lives outside the default `thought-bank/` folder.
3. Create `<bank>/index.md` with this header:

```markdown
# Thought bank ledger

| Date | Author | Theme | Core take or story | Status | Session |
|---|---|---|---|---|---|
```

Done when `<bank>/index.md` exists and is readable.

## 2. Read the ledger for dedup

Before proposing themes or asking questions, read `<bank>/index.md`.

- Treat every listed take or story as already covered.
- Do not ask the user to re-explain a covered take.
- Revisit a covered theme only when targeting a distinct angle: a new lived story, an opposing take, a deeper failure mode, or a different audience. Name how the new angle differs from the ledger row.

## 3. Capture thoughts verbatim

Write raw thoughts into `<bank>/sessions/YYYY-MM-DD-<slug>.md` as the session runs, after each answer rather than only at the end.

- Keep the speaker's actual words, analogies, stories, and conviction.
- Fix obvious voice-transcription errors only when the intended word is clear. Keep the spoken rhythm intact.
- Tag each entry with the theme and question that triggered it so a reader later knows the prompt behind the thought.

## 4. Update the ledger

After logging a session or standalone thought, append one row per distinct take, story, or analogy to `<bank>/index.md`.

- `Status` is one of `raw`, `handed-off`, or `published`.
- Keep each `Core take or story` cell to one concrete sentence so future threads can scan the whole ledger in one read.
- Link `Session` as a relative path such as `sessions/2026-12-03-park-session.md`.
