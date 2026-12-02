# Editorial HTML patterns and token contract

Consult this reference when writing CSS, SVG, and responsive layouts for an `editorial-html` document. Treat these as composable mechanisms, not a fixed page template: include only the blocks the subject actually needs.

## Host theme token contract

### Inside T3 Code (`html_preview` / `html_render`)

T3 Code injects `:root` theme tokens and sets the thread background, base text color, and font on the frame. Consume those tokens directly and **never** redefine them on `:root`, or you will break dark/light theme switching.

Primary tokens to use:
- Ink and surfaces: `--foreground`, `--muted-foreground`, `--background`, `--muted`, `--card`, `--border`
- Semantic signal (use sparingly): `--success`, `--destructive`
- Shape and type: `--radius`, `--font-sans`, `--font-mono`

Frame rules enforced by `html_render`:
- Leave `html`, `body`, and the outer wrapper (`.doc`) with no background color, no outer card border, and no outer side padding.
- Never use `vh` units or `height: 100%` on `html` or `body` (both break auto-sizing).
- Give charts and SVG wrappers fixed pixel heights so content determines total document height cleanly.

### Standalone HTML (opened from disk or Postplan)

When the document opens outside T3 Code (where host tokens do not exist), define the same token names once on `:root` with a `@media (prefers-color-scheme: dark)` block, set `background: var(--background)` on `body`, and center `.doc` (`max-width: 704px; margin: 0 auto; padding: 32px 20px 64px`):

```css
:root {
  color-scheme: light dark;
  --background: #ffffff;
  --foreground: #141414;
  --muted: #f4f4f5;
  --muted-foreground: #66666e;
  --border: #e4e4e7;
  --success: #15803d;
  --destructive: #dc2626;
  --radius: 10px;
  --font-sans: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", sans-serif;
  --font-mono: ui-monospace, SFMono-Regular, Menlo, monospace;
}
@media (prefers-color-scheme: dark) {
  :root {
    --background: #0d0d0f;
    --foreground: #f4f4f5;
    --muted: #18181b;
    --muted-foreground: #a1a1aa;
    --border: #27272a;
    --success: #4ade80;
    --destructive: #f87171;
  }
}
```

## Typography and chapter rhythm

- Single reading measure: `.doc { width: 100%; max-width: 704px; display: flex; flex-direction: column; gap: 40px; }`
- Body prose: `font-size: 15px; line-height: 1.68; color: var(--foreground);`
- Heading hierarchy (sentence case, weight `650`, tight negative tracking):
  - `h1`: `23px`, `letter-spacing: -0.025em`, `line-height: 1.26`
  - `h2`: `18.5px`, `letter-spacing: -0.02em`, `line-height: 1.3`
  - `h3`: `15px`, `letter-spacing: -0.01em`, `line-height: 1.35`, `margin-top: 10px`
- Quiet chapter kicker (index or date only): `12px`, weight `600`, `letter-spacing: 0.05em`, `text-transform: uppercase`, `color: var(--muted-foreground)`
- Tabular figures: `.mono { font-family: var(--font-mono, ui-monospace, monospace); font-variant-numeric: tabular-nums; }`
- Semantic text helpers: `.pos { color: var(--success); font-weight: 600; }` and `.neg { color: var(--destructive); font-weight: 600; }`
- Chapter divider: `.chapter + .chapter { padding-top: 34px; border-top: 1px solid var(--border); }`

## Composable blocks

### Lead verdict rule (zero box chrome)

```css
.verdict {
  padding-left: 18px;
  border-left: 2px solid var(--foreground);
  display: flex;
  flex-direction: column;
  gap: 10px;
}
```

### Borderless metric strip

Use 2 to 4 headline numbers framed only by top and bottom hairlines:

```css
.metrics {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px 24px;
  padding: 18px 0;
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}
.metric-val { font-size: 21px; font-weight: 650; letter-spacing: -0.025em; line-height: 1.2; }
.metric-desc { font-size: 13px; color: var(--muted-foreground); line-height: 1.45; }
```

### Quiet tinted visual band and monochrome segmented toggle

Reserve `.visual-band` strictly for interactive charts, proportional bars, and simulators. Place segmented toggles directly beside the chart title or parameter row so every click updates the visual and bottom readout in place.

```css
.visual-band {
  background: var(--muted);
  border-radius: var(--radius, 10px);
  padding: 20px 22px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.seg {
  display: inline-flex;
  background: var(--background, var(--card));
  padding: 3px;
  border-radius: 7px;
  gap: 2px;
  flex-wrap: wrap;
}
.seg button {
  appearance: none;
  border: 0;
  background: transparent;
  color: var(--muted-foreground);
  font: 500 12.5px/1.2 inherit;
  padding: 5px 11px;
  border-radius: 5px;
  cursor: pointer;
  white-space: nowrap;
  transition: background 120ms ease, color 120ms ease;
}
.seg button:hover { color: var(--foreground); }
.seg button[aria-pressed="true"] {
  background: var(--foreground);
  color: var(--background);
}
.seg button:focus-visible {
  outline: 2px solid var(--foreground);
  outline-offset: 2px;
}
```

For multi-segment composition bars or comparative series inside `.visual-band`, assign `var(--success)` to the target/winning slice, `var(--destructive)` (at `0.72` to `1` opacity) to the real drag/risk slice, and step all neutral slices through `var(--foreground)` opacity (`0.42`, `0.24`, `0.14`, `0.08`).

### Responsive hairline rows (instead of wide `<table>` tags)

```css
.rows { display: flex; flex-direction: column; }
.row-head {
  display: grid;
  gap: 16px;
  padding-bottom: 9px;
  border-bottom: 1px solid var(--border);
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--muted-foreground);
}
.row {
  display: grid;
  gap: 16px;
  padding: 13px 0;
  border-bottom: 1px solid var(--border);
  align-items: start;
}
.row:last-child { border-bottom: 0; padding-bottom: 0; }
.r-right { text-align: right; white-space: nowrap; }
```

Give each row table its own column template sized to its actual content (`grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr) 92px;`). Always use `minmax(0, ...)` on flexible text columns so long strings wrap instead of blowing out the grid width.

When `.row-head` hides on narrow screens, ensure numeric or terse cells stay legible on their own (include units in the text, like `$80,000/mo`, or add a mobile-only `data-label` prefix via `::before`).

### Timeline / operating rhythm rows and numbered rules

- **Two-column step rows:** `grid-template-columns: 132px minmax(0, 1fr); gap: 18px; padding-bottom: 16px; border-bottom: 1px solid var(--border);` with a quiet bold date/step label on the left and heading plus full text on the right.
- **Numbered non-negotiables:** `grid-template-columns: 28px minmax(0, 1fr); gap: 14px;` with a tabular `01`, `02`, `03` index in `var(--muted-foreground)` beside a `15px` title and `14.5px` muted body.

### Borderless collapsible receipts

```css
summary {
  cursor: pointer;
  font-size: 13.5px;
  font-weight: 600;
  color: var(--muted-foreground);
  list-style: none;
  display: inline-flex;
  align-items: center;
  gap: 7px;
}
summary::-webkit-details-marker { display: none; }
summary::before { content: "+"; font-family: var(--font-mono, monospace); color: var(--foreground); }
details[open] summary::before { content: "-"; }
.details-body {
  margin-top: 14px;
  padding-left: 16px;
  border-left: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  gap: 10px;
  font-size: 13.5px;
  color: var(--muted-foreground);
  line-height: 1.6;
}
```

### Inline SVG charts

- Use `var(--border)` dashed gridlines (`stroke-dasharray="3 3"`), `var(--foreground)` for the primary series (`stroke-width="2.4"`), `var(--muted-foreground)` dashed for baselines, and `var(--success)` / `var(--destructive)` only for the decisive target or gap annotation.
- Place milestone values and series names directly beside the line or point they describe instead of adding a separate legend box.
- **Phone legibility:** A `viewBox="0 0 648 252"` SVG shrinks to ~55% at `390px`, turning `12px` SVG text into ~6.6px. Keep SVG charts readable on phones by using generous SVG font sizes (`13px` to `15px`) with concise labels, switching to a narrower mobile viewBox via JS/CSS when a chart is dense, or pairing the chart with the live `.readout-grid` underneath so the key figures always render in crisp HTML text.

## Mobile stacking and motion rules

Place this `@media` block at the bottom of `<style>` and list any custom `.cols-*` column classes alongside `.row` so desktop templates never win on specificity:

```css
@media (max-width: 580px) {
  .metrics, .readout-grid { grid-template-columns: 1fr; gap: 14px; }
  .row-head { display: none; }
  .row, .cols-a, .cols-b { grid-template-columns: 1fr; gap: 6px; }
  .r-right { text-align: left; }
  .step-row { grid-template-columns: 1fr; gap: 4px; }
  .visual-band { padding: 16px; }
  .track { display: none; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { transition: none !important; animation: none !important; }
}
```

## Four-view QA checklist

Run `html_preview` across all four combinations before calling `html_render`:
1. `width: 728, appearance: "dark"`
2. `width: 728, appearance: "light"`
3. `width: 390, appearance: "dark"`
4. `width: 390, appearance: "light"`

Inspect every PNG for:
- Zero horizontal scroll or clipped text at the right edge on `390px`.
- Zero overlapping SVG labels, axis ticks, or wrapped segmented toggle buttons.
- High-contrast active toggles (`--foreground` bg with `--background` text) and visible hairlines in both dark and light mode.
- Stacked mobile rows that still make sense without their hidden column header.
- Empty `consoleMessages` array (zero JS runtime errors on load).
