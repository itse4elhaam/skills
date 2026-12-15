---
name: postplan-html-default
description: Default to full-browser Postplan pages (editorial-html + html-communication) whenever the user asks for an HTML document, report, review, plan, dossier, comparison, or visual write-up, instead of T3 Code inline html_render.
---

# Postplan HTML default

When the user asks for an HTML document, report, review, plan, dossier, comparison, or visual write-up, publish a full-browser **Postplan** page by default instead of rendering inside T3 Code's narrow inline `html_render` frame.

## Default delivery path

1. **Design with `editorial-html`.** Follow `editorial-html` and its `references/standalone.md` (warm paper light mode, soft charcoal dark mode, `Newsreader` + `Inter` + `JetBrains Mono`, `1260px` full-browser shell, layered cards, and URL-hash state when interactive). Apply `unslop` to all copy.
2. **Make visuals Postplan-safe.** Postplan hosts only HTML, so local filesystem paths (`chart.png`, `/abs/path/shot.png`) break after upload.
   - Prefer inline SVG for diagrams and charts. Because Postplan blocks external `<script src>` tags, pre-render any Mermaid diagram to inline `<svg>` using Mermaid v11 `look: 'handDrawn'` Excalidraw styling (see [show-me/references/mermaid-handdrawn.md](../show-me/references/mermaid-handdrawn.md)) instead of loading Mermaid from a CDN.
   - For raster images or screenshots, either upload them to an HTTPS host and link the `https://` URL, or embed compressed `data:image/webp;base64,...` or `data:image/jpeg;base64,...` data URIs that keep the total upload under the byte limit reported by `postplan check --json`.
3. **Verify and publish via `html-communication`.** Run `postplan check <path>`, fix any errors or warnings until it reports `Ready.`, then run `postplan upload <path> --json` and report the local path, `url`, and `versionUrl`.

## When not to use Postplan

Use an alternative only when one of these applies:

- **Flow and state explanations:** explaining a workflow, state machine, lifecycle, or system flow defaults to an inline Markdown Mermaid `stateDiagram-v2` block in chat (see `show-me`), not an HTML or Postplan page, unless the user asks for an HTML report or dossier.
- **Explicit inline request:** the user explicitly asks for an inline T3 Code render, or invokes `$show-me` for an inline HTML preview (`html_preview` + `html_render`).
- **Inline-only skill:** a workflow that requires an inline T3 board (such as `visual-grilling`).
- **Explicit local-only request:** the user asks for a local HTML file on disk without publishing.
- **Postplan unavailable:** `postplan check --json` fails and cannot be resolved in the session (report the blocker before falling back).
