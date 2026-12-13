---
name: editorial-html
description: Warm paper editorial-app visual system for Postplan pages (default for HTML reports, reviews, plans, dossiers, and visual write-ups via html-communication). Use impeccable for non-Postplan HTML and UI design (except truedevs-design).
---

# Editorial HTML (Postplan)

Use this skill for **Postplan** pages published via `html-communication`, which are the default for HTML reports, reviews, plans, dossiers, comparisons, and visual write-ups (see `postplan-html-default`). For non-Postplan HTML and frontend design (explicit inline T3 Code renders, local-only dossiers, web UI, visual boards), use the `impeccable` skill. For TrueDevs sections, use `truedevs-design`.

- **Postplan (`1260px`):** Warm paper editorial-app layout with `Newsreader` + `Inter` + `JetBrains Mono`, layered surface cards, sticky topbar and sidebar TOC, and interactive filters/voting when the reader is deciding. Read [references/standalone.md](references/standalone.md).

## Build and check

1. **Choose the structure.** Open with the verdict and key baseline figures, then sequence chapters by decision order.
2. **Apply the Postplan reference.** Read [references/standalone.md](references/standalone.md) for the warm paper / charcoal palette, serif + sans + mono typography, `1260px` shell, layered cards, and URL-hash state persistence. Apply `unslop` to every heading, paragraph, row cell, and chart label.
3. **Verify across views.** Preview the page in both light and dark mode at desktop and phone (`390px`) widths: zero console errors, zero horizontal overflow, legible labels, and clean default interactive state.
4. **Publish.** Deliver through `html-communication` (`postplan check` then `postplan upload`).
