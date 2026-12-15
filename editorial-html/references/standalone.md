# Standalone and Postplan HTML design system

Use this reference when an HTML document opens in a full browser tab (local file or Postplan) rather than inside T3 Code's narrow `728px` inline frame. Treat these as composable patterns: include the shell, toolbar, or decision controls only when the document's length or reader task earns them.

## Palette and themes

Default to warm paper light mode (`data-theme="light"`) with a soft charcoal dark mode (`data-theme="dark"`), toggled via a topbar button (and optionally initialized from `prefers-color-scheme` or URL hash state). Avoid pure `#000` / `#fff` dark mode.

```css
:root {
  --bg: #FAF9F5;
  --surface: #FFFFFF;
  --subtle: #F2EFE8;
  --subtle-2: #EAE5DA;
  --ink: #17171B;
  --ink-2: #4B4E57;
  --ink-3: #7A7D87;
  --border: #E4DFD4;
  --border-strong: #CCC5B7;
  --accent: #C2410C;
  --accent-bg: #FFF3ED;
  --good: #15803D;
  --good-bg: #EBF9F0;
  --info: #4338CA;
  --info-bg: #EEF2FF;
  --teal: #0F766E;
  --teal-bg: #ECFEFF;
  --warn: #B45309;
  --warn-bg: #FEF7E6;
  --bad: #B91C1C;
  --bad-bg: #FDF0F0;
  --shadow-sm: 0 1px 3px rgba(23, 23, 27, 0.04);
  --shadow-md: 0 8px 24px rgba(23, 23, 27, 0.07);
  --radius: 14px;
  --serif: "Newsreader", Georgia, serif;
  --sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
  color-scheme: light;
}

[data-theme="dark"] {
  --bg: #121215;
  --surface: #1A1A1F;
  --subtle: #222229;
  --subtle-2: #2A2A33;
  --ink: #F3F2EE;
  --ink-2: #B3B3BC;
  --ink-3: #82838E;
  --border: #2C2C35;
  --border-strong: #3E3E4B;
  --accent: #FB923C;
  --accent-bg: rgba(251, 146, 60, 0.13);
  --good: #4ADE80;
  --good-bg: rgba(74, 222, 128, 0.12);
  --info: #818CF8;
  --info-bg: rgba(129, 140, 248, 0.14);
  --teal: #2DD4BF;
  --teal-bg: rgba(45, 212, 191, 0.12);
  --warn: #FBBF24;
  --warn-bg: rgba(251, 191, 36, 0.12);
  --bad: #F87171;
  --bad-bg: rgba(248, 113, 113, 0.12);
  --shadow-sm: 0 1px 3px rgba(0, 0, 0, 0.25);
  --shadow-md: 0 10px 28px rgba(0, 0, 0, 0.35);
  color-scheme: dark;
}
```

Use the three neutral tiers consistently so the page has depth without visual clutter:
- `--bg` for the page canvas and recessed inputs.
- `--surface` for elevated cards, toolbars, and tables (`1px solid var(--border)`, `box-shadow: var(--shadow-sm)`).
- `--subtle` for inner signal strips, table headers, and segmented control tracks.

## Typography and scale

Load Google Fonts on Postplan and web-opened pages, with system fallbacks so offline files still render cleanly:

```html
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600;700&family=Newsreader:opsz,wght@6..72,500;6..72,600&display=swap" rel="stylesheet" />
```

Pair editorial serif headings with clean sans body and crisp monospace metadata:
- `body`: `var(--sans)`, `16px`, `line-height: 1.6`, `-webkit-font-smoothing: antialiased`.
- `.eyebrow`: `var(--mono)`, `12px`, weight `700`, uppercase, `letter-spacing: 0.06em`, `color: var(--accent)`.
- `h1`: `var(--serif)`, `clamp(34px, 4.4vw, 52px)`, weight `500`, `line-height: 1.09`, `letter-spacing: -0.025em`.
- `h2`: `var(--serif)`, `clamp(26px, 3vw, 34px)`, weight `500`, `line-height: 1.15`, `letter-spacing: -0.02em`.
- Card title (`h3`): `var(--serif)`, `24px`, weight `500`, `line-height: 1.22`, `letter-spacing: -0.015em`.
- `.lead`: `18px`, `line-height: 1.58`, `color: var(--ink-2)`, `max-width: 66ch`.
- IDs, counts, KPI figures, table headers, and pill tags: `var(--mono)` with `font-variant-numeric: tabular-nums`.

## Page shell (`1260px`)

For multi-section briefs, audits, and decision boards, use a sticky topbar and a two-column editorial shell:

- **Sticky topbar (`.topbar`):** `position: sticky; top: 0; z-index: 40;` with `background: color-mix(in srgb, var(--bg) 92%, transparent); backdrop-filter: blur(10px); border-bottom: 1px solid var(--border);`. Left side holds brand dot, document title, and mono date/subtitle; right side holds utility actions (theme toggle, copy share link, primary CTA).
- **Two-column shell (`.shell`):** `max-width: 1260px; margin: 0 auto; padding: 0 max(20px, 3vw) 88px; display: grid; grid-template-columns: 220px minmax(0, 1fr); gap: clamp(28px, 4vw, 60px); align-items: start;`.
- **Sticky sidebar (`.sidebar`):** `position: sticky; top: 74px;` with grouped TOC links (`active` state tinted with `--accent-bg` / `--accent`) and an optional live summary card (`--surface`, `1px solid var(--border)`) showing live counts.
- **Mobile collapse (`@media (max-width: 960px)`):** Collapse `.shell` to `1fr`, hide `.sidebar`, and show a compact `<details class="mobile-nav">` jump menu at the top of `<main>`.
- **Single-section or short pages:** Drop the sidebar and center `<main>` at `max-width: 920px`.

## Scannable blocks and layered cards

- **Opening KPI strip (`.kpi-grid`):** 4-column grid (`repeat(4, minmax(0, 1fr))`, collapsing to `2` columns below `720px`) of `--surface` cards with `24px` mono values and `12.5px` `--ink-3` labels.
- **Section header (`.sec-head`):** Flex row with eyebrow + serif `h2` + short description on the left and a mono count badge on the right, underlined by `1px solid var(--border)`.
- **Structured item cards (`.idea-card` / `.item-card`):**
  1. Top bar: solid dark mono ID badge (`background: var(--ink); color: var(--bg)`), soft-tinted category/format pills (`border-radius: 99px`, semantic `*-bg` fill + `22%` color-mixed border), and inline decision/action segmented bar on the right.
  2. Serif `24px` title.
  3. Key callout or verdict (`border-left: 3px solid var(--accent); background: var(--accent-bg); border-radius: 0 8px 8px 0; padding: 9px 14px;`) with a small mono label above the quoted or highlighted line.
  4. Readable body paragraph (`15.5px`, `line-height: 1.62`, `max-width: 72ch`, `color: var(--ink-2)`).
  5. Compact 4-column signals strip (`background: var(--subtle); border-radius: 10px; padding: 12px;`, collapsing to `2` columns below `680px`) with `10.5px` uppercase mono keys and `13.5px` weighted values.
  6. Expandable `<details>` drawer separated by `border-top: 1px solid var(--border)` holding a 2-column grid of `--bg` detail cells and an optional note textarea.
- **Comparison matrix (`.matrix-wrap`):** `--surface` rounded container with `overflow-x: auto`, `--subtle` uppercase mono `<th>` header row, subtle row hover tint, and `min-width: 720px` on the table so columns stay aligned on narrow screens.

## Interactive decision boards and Postplan-safe state

When the reader is choosing, prioritizing, or reviewing options, turn the page into a working tool rather than a passive wall of text:
- **Filter toolbar:** `--surface` card with pill filter groups (active pill inverted: `background: var(--ink); color: var(--bg)`) and a live search input.
- **Live derived UI:** Clicking a card's decision button (for example `Priority` / `Keep` / `Skip`) updates card border highlight, KPI counts, sidebar summary, comparison matrix row, and a dark high-contrast export summary box (`background: var(--ink); color: var(--bg)`) in place.
- **URL-hash state persistence:** Postplan sandboxes block `localStorage` and cookies. Encode votes, notes, and theme as base64url JSON in `location.hash` (`#v1=...`) via `history.replaceState` so selections survive reloads and can be shared through a "Copy share link" button.
- **Print stylesheet:** Hide `.topbar`, `.sidebar`, `.toolbar`, vote controls, `.export-box`, and `.mobile-nav` under `@media print`, switch to white background and black ink, and set `break-inside: avoid` on cards.

## Mermaid diagrams (hand-drawn)

When a page includes a Mermaid diagram, use the Mermaid v11 `look: 'handDrawn'` Excalidraw-style configuration (warm paper light / soft charcoal dark palette, handwritten label font) in [show-me/references/mermaid-handdrawn.md](../../show-me/references/mermaid-handdrawn.md). Because Postplan blocks external `<script src>`, pre-render Mermaid diagrams to inline `<svg>` before uploading to Postplan.
