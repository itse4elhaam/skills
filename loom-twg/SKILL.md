---
name: loom-twg
description: Loom via Atlassian TWG CLI. Use whenever the user mentions Loom (dictation may mishear it as Lune, Lumen or Loon), searches recordings, checks if a video is uploaded, inspects transcripts/comments/spaces, or uploads/manages Loom recordings.
---

# Loom via TWG CLI

Use the installed Atlassian TWG CLI (`twg`, verified at `~/.local/share/glint/twg`) for all Loom reads and writes instead of guessing or opening a browser. Pass `-o json` when parsing output.

- **Discover commands progressively:** Run `twg loom --help`, `twg videos --help`, or read [REFERENCE.md](REFERENCE.md) for exact subcommands and flags.
- **Auth boundary:** If auth fails, check `twg whoami` / `twg doctor` and ask the user to log in. Never accept Atlassian consent, log in on the user's behalf, or expose tokens.
- **Search order & Rovo credits:** Prefer direct ID/URL lookup (`loom video get`) or local-filtered `videos query --owned-only` before `--query` (which burns Rovo credits). On `CREDITS_EXHAUSTED`, fall back to `--owned-only` or ask for the URL/ID—never claim a video is missing when search failed on credits.
- **Upload safety:** Never re-upload on exit code `3` (the video is already published; only visibility failed—set visibility instead). Only rename, move, share, change visibility, or delete existing videos when explicitly asked.
