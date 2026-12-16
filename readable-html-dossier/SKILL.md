---
name: readable-html-dossier
description: Use when creating a standalone HTML report, dossier, investigation brief, review findings document, or human-readable context page from agent research.
---

# Readable HTML Dossier

A dossier is a standalone HTML page the reader looks at to understand a situation and decide, fast. HTML earns its place over a chat reply by showing: the reader gets the point from headings and visuals alone, and reads prose only to go deeper.

## Steps

1. **Name the decision.** Write down the decision the reader brings to this page and your answer to it.
   Completion: the first screen holds the answer as a one-line headline and one visual that carries it.

2. **Give every point a visual.** List the points the reader needs, ranked most consequential first, and show each in the form that fits it:
   - flow, sequence, or architecture → diagram
   - options or trade-offs → comparison matrix
   - a change → before/after diff or side-by-side
   - ranking, severity, or size → scored table or bar strip
   - states and transitions → state diagram
   - events over time → timeline
   - structure or ownership → tree
   - a code location → short annotated snippet
   A point with no visual form becomes one callout.
   Completion: every section opens with its visual.

3. **Caption, don't explain.** Under each visual, write at most two sentences: what to notice and why it matters. Put the evidence (`file:line` links, quotes, command output) and any longer reasoning in a collapsed `<details>` beneath it.
   Completion: headings, visuals, and captions alone carry the whole argument, and every claim has its evidence one click away.

4. **Design and build the page.** Default to a full-browser Postplan page styled with [editorial-html/references/standalone.md](../editorial-html/references/standalone.md) and published via `html-communication` (see `postplan-html-default`), while meeting the [page requirements](REFERENCES.md#page-requirements). If the user explicitly asks for a local-only file or inline render, use the `impeccable` skill (Read mode) instead. Draw diagrams as inline SVG with `/diagram-design`, interactive system flows with `/architecture-diagram`, and charts with `/dataviz`. When a `DOC_MAP.html` sits in the output folder or one above it, or the caller says the map will open this dossier, also embed the [reading progress tracker](REFERENCES.md#reading-progress-tracker). Save where the caller asks; use `/tmp` only for one-off reports.
   Completion: the file opens straight from disk without external scripts, renders cleanly even offline via font fallbacks, and every `h2` and `h3` carries a stable `id`.

5. **Look at it.** Render the page at about 1280px and 375px wide and view both renders, through the host's HTML preview tool when one exists, otherwise a headless screenshot with `/agent-browser`. Skim each render the way the reader will: headings, visuals, captions.
   Completion: the skim gives the answer and the reason at both widths, visuals stay legible in both themes, the page never scrolls sideways, and you fixed what the renders showed.

6. **Hand it over.** For Postplan delivery, including updates and Neon-authored pages, follow `~/.agents/skills/neon-review/SKILL.md`. Get a fresh Neon review scoring at least 9.5/10 for readability and at least 9.5/10 for comprehension before `postplan check <path>` sends content. Pathless `postplan check --json` can run earlier. If review fails or is unavailable, hold the files privately and report the blocker. Then verify through `html-communication` using `postplan check <path>` with `postplan` or an alternate runner. After any edit, including check fixes, repeat Neon review and run `postplan check <path>` again. Upload only unchanged reviewed `Ready.` files with `postplan upload <path> --json` or the receipt `updateCommand`, and report the local path, `url`, and `versionUrl`. For explicit local-only requests, follow the reader-facing prose scope in `~/.agents/skills/neon-review/SKILL.md`, hold the file privately if required review fails or is unavailable, and report the absolute path without opening a browser or other UI.
   Completion: the user has the local path, `url`, and `versionUrl` for an unchanged reviewed `Ready.` Postplan upload, has the absolute path with no UI opened for a local-only dossier that meets `neon-review` scope, or has a blocker report with the files held privately.
