---
name: postplan-html-default
description: Default to full-browser Postplan pages (impeccable + the postplan CLI) for any HTML artifact, named or implied: an HTML page, explainer, report, review, plan, dossier, comparison, prototype write-up, or visual doc, instead of T3 Code inline html_render. Also use to find or fetch an earlier Postplan.
---

# Postplan HTML default

When the user asks for any HTML artifact (an HTML page, explainer, report, review, plan, dossier, comparison, prototype write-up, or visual doc), publish a full-browser **Postplan** page by default instead of rendering inside T3 Code's narrow inline `html_render` frame.

## Default delivery path

1. **Design with `impeccable`.** Use the `impeccable` skill (Read mode for reports, plans, reviews, and dossiers; or the mode that fits the brief) for all visual design, layout, typography, and color. Apply `unslop` to all copy. Build a page meant to be read end to end (an article, dossier or research write-up) with the `longread` skill, which carries the house reading kit.
2. **Make visuals Postplan-safe.** Postplan hosts only HTML, so local filesystem paths (`chart.png`, `/abs/path/shot.png`) break after upload.
   - Prefer inline SVG for diagrams and charts. Because Postplan blocks external `<script src>` tags, pre-render any Mermaid diagram to inline `<svg>` using Mermaid v11 `look: 'handDrawn'` Excalidraw styling (see [show-me/references/mermaid-handdrawn.md](../show-me/references/mermaid-handdrawn.md)) instead of loading Mermaid from a CDN.
   - For raster images or screenshots, either upload them to an HTTPS host and link the `https://` URL, or embed compressed `data:image/webp;base64,...` or `data:image/jpeg;base64,...` data URIs that keep the total upload under the byte limit reported by `postplan check --json`.
3. **Pass Neon review first.** Follow `~/.agents/skills/neon-review/SKILL.md` for every Postplan page, including updates and Neon-authored pages. Get a fresh Neon review scoring at least 9.5/10 for readability and at least 9.5/10 for comprehension before `postplan check <path>` sends content. Pathless `postplan check --json` can run earlier. If review fails or is unavailable, hold the files privately and report the blocker.
4. **Verify and publish.** Follow [REFERENCE.md](REFERENCE.md) for the CLI runner, readiness check, service limits, multi-page folders, and stable URLs. Run `postplan check <path>` with `postplan` or an alternate runner, and fix any error or warning it reports. After any edit, including check fixes, repeat step 3 and run `postplan check <path>` again. Upload only when the check reports `Ready.` and the files are unchanged since the passing Neon review. Run `postplan upload <path> --json` or the receipt `updateCommand`, then report the local path, `url`, and `versionUrl`.

## Find earlier Postplans

`postplan list --search <query>` searches all of Elhaam's drafts by project, title, harness, model, headings, and page text. `postplan download <draft>` saves one (by ID, custom name, or URL) to edit and upload again.

## When not to use Postplan

Use an alternative only when one of these applies:

- **Flow and state explanations:** explaining a workflow, state machine, lifecycle, or system flow defaults to an inline Markdown Mermaid `stateDiagram-v2` block in chat, not an HTML or Postplan page, unless the user asks for an HTML report or dossier.
- **Explicit inline request:** the user explicitly asks for an inline T3 Code render, or invokes `$show-me` for an inline HTML preview (`html_preview` + `html_render`).
- **Inline-only skill:** a workflow that requires an inline T3 board (such as `visual-grilling`).
- **Explicit local-only request:** the user asks for a local HTML file on disk without publishing.
- **Postplan unavailable:** `postplan check --json` fails and cannot be resolved in the session (report the blocker before falling back).
