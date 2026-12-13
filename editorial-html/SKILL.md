---
name: editorial-html
description: Warm paper editorial-app visual system for Postplan pages (paired with html-communication). For all other HTML and UI design (except truedevs-design), use impeccable.
---

# Editorial HTML (Postplan)

Use this skill only for **Postplan** pages published via `html-communication`. For all other HTML and frontend design (inline T3 Code renders, standalone dossiers, web UI, visual boards), use the `impeccable` skill — except TrueDevs sections, which use `truedevs-design`.

- **Postplan (`1260px`):** Warm paper editorial-app layout with `Newsreader` + `Inter` + `JetBrains Mono`, layered surface cards, sticky topbar and sidebar TOC, and interactive filters/voting when the reader is deciding. Read [references/standalone.md](references/standalone.md).

## Build and check

1. **Choose the structure.** Open with the verdict and key baseline figures, then sequence chapters by decision order.
2. **Apply the Postplan reference.** Read [references/standalone.md](references/standalone.md) for the warm paper / charcoal palette, serif + sans + mono typography, `1260px` shell, layered cards, and URL-hash state persistence. Apply `unslop` to every heading, paragraph, row cell, and chart label.
3. **Verify across views.** Preview the page in both light and dark mode at desktop and phone (`390px`) widths: zero console errors, zero horizontal overflow, legible labels, and clean default interactive state.
4. **Publish.** Deliver through `html-communication` (`postplan check` then `postplan upload`).
