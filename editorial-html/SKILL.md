---
name: editorial-html
description: Build editorial HTML documents (plans, audits, decision boards, deep-dives, strategy briefs). Uses borderless host-theme layout for inline T3 Code renders and a warm paper editorial-app system for standalone browser and Postplan pages. Pairs with html-taste for composition and show-me for inline T3 Code rendering.
---

# Editorial HTML

Build editorial HTML documents matched to the surface where the reader opens them:

- **Inline T3 Code (`html_preview` / `html_render`, `728px`):** Borderless, monochrome-first layout that sits directly on the thread canvas using host CSS tokens. Read [references/patterns.md](references/patterns.md).
- **Standalone browser or Postplan (`1260px`):** Warm paper editorial-app layout with `Newsreader` + `Inter` + `JetBrains Mono`, layered surface cards, sticky topbar and sidebar TOC, and interactive filters/voting when the reader is deciding. Read [references/standalone.md](references/standalone.md).

Do not force the narrow `728px` borderless chat-bubble layout onto full-browser or Postplan pages.

## When to pair with sister skills

- **Composition with `html-taste`.** Use `html-taste` first to decide what goes on the first screen, which comparison or chart answers the reader's question, and how marks carry their own labels. Use `editorial-html` for the borderless layout, typography, monochrome restraint, and responsive patterns.
- **Inline T3 Code delivery with `show-me`.** When `show-me` renders a multi-section plan, audit, or explanation in T3 Code, build the page with `editorial-html` and deliver it through `html_preview` then `html_render`.
- **Visual-only briefs with `readable-html-dossier`.** Choose `readable-html-dossier` when every section must shrink to a visual plus a two-sentence caption. Choose `editorial-html` when full readable prose belongs inline beside interactive charts and hairline rows.
- **Shareable links with `html-communication`.** Use `html-communication` when publishing the finished file to Postplan.
- **Prose with `unslop`.** Apply `unslop` to every heading, paragraph, row cell, and chart label.

## Inline T3 Code design principles (`728px` thread frame)

1. **Borderless flow on the host canvas.** Leave `html`, `body`, and the outer document container without a background fill, outer card, border, or side padding. Separate chapters with 34px to 44px of vertical whitespace and one quiet `1px solid var(--border)` top hairline. Frame an opening verdict with a single `2px solid var(--foreground)` left rule and frame headline metrics between top and bottom hairlines rather than 4-sided cards or colored left stripes.
2. **Real reading prose and crisp hierarchy.** Write complete, informative paragraphs in a single reading column (`max-width: 680px to 704px`, `15px` body, `1.65 to 1.7` line-height) rather than stripped-down 5-word widget bullets. Use sentence-case headings with tight tracking (`h1` ~23px, `h2` ~18.5px, `h3` ~15px, weight 650), reserve muted uppercase micro-kickers (`12px`) strictly for quiet section indices or dates, and set numbers, money, and dates in `var(--font-mono)` with `font-variant-numeric: tabular-nums`. Tuck raw logs or audit receipts into a borderless `<details>` block.
3. **Quiet monochrome plus scarce semantic color.** Keep 90% or more of pixels monochrome (`var(--foreground)`, `var(--muted-foreground)`, `var(--border)`, `var(--background)`). Style active toggle controls as inverted monochrome (`background: var(--foreground); color: var(--background)`), never accent blue. Reserve `var(--success)` strictly for the primary positive target or signal and `var(--destructive)` strictly for real risks, bleeds, or failures. Differentiate secondary chart series by stepping `var(--foreground)` opacity (`0.42`, `0.24`, `0.14`, `0.08`).
4. **One quiet stage for interactive visuals.** Wrap interactive charts, proportional bars, and simulators in a single borderless soft tinted band (`background: var(--muted)`, `border-radius: var(--radius, 10px)`, zero border). Keep prose chapters directly on the host background.
5. **Adjacent interactive controls.** Place segmented toggles directly beside the chart, bar, or live readout they control inside the same tinted band so clicking a parameter updates the visual and live numbers in place. Label SVG marks directly on the drawing rather than pushing readers to a separate legend.
6. **Responsive hairline rows instead of overflowing tables.** Build comparisons, deal lists, timelines, and numbered rules as semantic CSS grids with horizontal `1px solid var(--border)` hairlines only (zero vertical borders, zero boxed cells). Below `580px`, stack columns cleanly to `1fr`, left-align numeric values, drop decorative secondary tracks, and keep every stacked value self-explanatory when column headers hide.
7. **Plain, unslopped copy.** Open with the conclusion in the headline and verdict rule so the first screen answers the reader's question. Write active voice with concrete numbers, zero em dashes, zero emojis, and zero decorative pills or badges around statuses (state a status in plain colored or weighted text beside the item).

## Build and check

1. **Choose the structure.** Open with the verdict and key baseline figures, then sequence chapters by decision order. Decide which 1 to 3 points earn an interactive visual band and which belong as hairline rows, timeline rows, or numbered rules.
2. **Consult the right pattern reference.**
   - Inside T3 Code (`html_preview` / `html_render`): read [references/patterns.md](references/patterns.md) and consume host theme CSS variables exclusively without redefining `:root`.
   - Standalone browser or Postplan: read [references/standalone.md](references/standalone.md) for the warm paper / charcoal palette, serif + sans + mono typography, `1260px` shell, layered cards, and URL-hash state persistence.
3. **Verify across four views.** Preview the file in both **dark** and **light** mode at **desktop (`728px`)** and **phone (`390px`)** via `html_preview` (or headless browser screenshots outside T3), and inspect every rendered PNG.
   Completion: zero console errors, zero horizontal overflow or right-edge clipping at 390px, legible SVG and control labels at both widths, clear contrast for active toggles and hairlines in both themes, and clean default state for every interactive control. Fix any defect and re-preview before rendering.
4. **Deliver.** In T3 Code, call `html_render` with the verified file and reported `contentHeight`, keeping the chat reply concise. Outside T3 Code, open or publish as requested (`html-communication` for Postplan).
