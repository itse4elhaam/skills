---
name: postplan-html-default
description: Default to full-browser Postplan pages (longread house kit + impeccable + the postplan CLI) for any HTML artifact, named or implied: an HTML page, explainer, report, audit, review, plan, dossier, comparison, prototype write-up, or visual doc, instead of T3 Code inline html_render. Also use to find or fetch an earlier Postplan.
---

# Postplan HTML default

When the user asks for any HTML artifact (an HTML page, explainer, report, review, plan, dossier, comparison, prototype write-up, or visual doc), publish a full-browser **Postplan** page by default instead of rendering inside T3 Code's narrow inline `html_render` frame.

## Default delivery path

1. **Use the house reading kit (`longread`) by default; apply `impeccable` craft floor and `unslop`.** For any Postplan page meant to be read or reviewed (articles, reports, audits, playbooks, plans, reviews, dossiers, briefs, research write-ups), start from the `longread` skill ([longread/SKILL.md](../longread/SKILL.md)) and its pinned kit (`#FAF9F5` warm paper + dark mode, Newsreader/Inter/JetBrains Mono, structured components instead of table walls, quantitative SVGs/illustrations), then apply `impeccable` Read mode's craft floor and `unslop` to all copy. Only skip `longread` when the brief calls for a custom interactive tool, mockup board, or explicit alternate aesthetic; even then, follow `impeccable` without letting `impeccable detect`'s `cream-palette` or `overused-font` warnings replace a warm editorial palette with a generic blue-gray dashboard.
2. **Make visuals Postplan-safe.** Postplan hosts only HTML, so local filesystem paths (`chart.png`, `/abs/path/shot.png`) break after upload.
   - Use inline SVG for quantitative charts and pre-rendered Mermaid flow diagrams, and compressed raster illustrations for conceptual visuals or editorial drawings (follow the visual standard in [longread/REFERENCE.md](../longread/REFERENCE.md)). Because Postplan blocks external `<script src>` tags, pre-render any Mermaid diagram to inline `<svg>` using Mermaid v11 `look: 'handDrawn'` Excalidraw styling (see [show-me/references/mermaid-handdrawn.md](../show-me/references/mermaid-handdrawn.md)) instead of loading Mermaid from a CDN.
   - For raster images or screenshots, either upload them to an HTTPS host and link the `https://` URL, or embed compressed `data:image/webp;base64,...` or `data:image/jpeg;base64,...` data URIs that keep the total upload under the byte limit reported by `postplan check --json`.
3. **Verify and publish.** Follow [REFERENCE.md](REFERENCE.md) for the CLI runner, readiness check, service limits, multi-page folders, and stable URLs. Run `postplan check <path>` with `postplan` or an alternate runner, and fix any error or warning it reports. After any edit, including check fixes, run `postplan check <path>` again. Upload only when the check reports `Ready.` Upload private by default: run `postplan upload <path> --private --json`, or the receipt `updateCommand` plus `--private`. Elhaam ruled on 2026-12-19: "keep Postplans private unless they're created for a public purpose." Use `--public` only when he says the page is meant for others. Don't strip content to make a page fit for the public; keep it private instead. Then report the local path, `url`, and `versionUrl`. When Elhaam explicitly asks for a Neon review, follow `~/.agents/skills/neon-review/SKILL.md` before `postplan check <path>`, which sends the content.

## Find earlier Postplans

`postplan list --search <query>` searches all of Elhaam's drafts by project, title, harness, model, headings, and page text. `postplan download <draft>` saves one (by ID, custom name, or URL) to edit and upload again.

## When not to use Postplan

Use an alternative only when one of these applies:

- **Flow and state explanations:** explaining a workflow, state machine, lifecycle, or system flow defaults to an inline Markdown Mermaid `stateDiagram-v2` block in chat, not an HTML or Postplan page, unless the user asks for an HTML report or dossier.
- **Explicit inline request:** the user explicitly asks for an inline T3 Code render, or invokes `$show-me` for an inline HTML preview (`html_preview` + `html_render`).
- **Inline-only skill:** a workflow that requires an inline T3 board (such as `visual-grilling`).
- **Explicit local-only request:** the user asks for a local HTML file on disk without publishing.
- **Postplan unavailable:** `postplan check --json` fails and cannot be resolved in the session (report the blocker before falling back).
