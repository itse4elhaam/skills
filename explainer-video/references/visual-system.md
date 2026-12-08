# Explainer video visual system and choreography

Consult this reference when authoring `scene_player.html` on top of [../assets/scene_shell.html](../assets/scene_shell.html).

## Palette and typography

Warm editorial paper canvas with high-contrast dark ink and scarce semantic color:

| Token | Value | Role |
|---|---|---|
| `--bg` | `#FAF9F5` | Warm paper canvas with subtle radial warmth |
| `--surface` | `#FFFFFF` | Elevated cards and charts |
| `--subtle` | `#F2EFE8` | Quiet secondary strips, bar tracks, footnotes |
| `--ink` | `#16181D` | Primary headings, active pill, key numbers |
| `--ink2` | `#4B505C` | Body copy, subtitles, secondary labels |
| `--ink3` | `#7D8391` | Metadata, axis units, inactive chapter pills |
| `--border` | `#E4E0D6` | 1px card strokes, header divider, chart baselines |
| `--accent` | `#C2410C` | Terracotta progress rail, brand dot, kickers, highlighted headline words |
| `--good` / `--good-bg` | `#15803D` / `#EBF9F0` | Winning metrics, target tiers, positive actions |
| `--bad` / `--bad-bg` | `#B91C1C` / `#FDF0F0` | Leaks, losses, dead tiers, failures |
| `--warn` / `--warn-bg` | `#B45309` / `#FEF7E6` | Cautions, partial signals, thresholds |

Font stack (loaded via Google Fonts and awaited with `document.fonts.ready`):
- Display serif: `"Newsreader", Georgia, serif` (`.h-hero` `74px`, `.h-sec` `52px`, weight `500`, tight negative tracking `-0.022em` to `-0.028em`)
- Body and UI: `"Inter", -apple-system, BlinkMacSystemFont, sans-serif` (`.sub-lead` `24px`, card titles `20px` to `26px`, body `17px` to `20px`; keep all readable copy at `15px` or larger)
- Numbers and kickers: `"JetBrains Mono", ui-monospace, monospace` with `font-variant-numeric: tabular-nums` (hero KPIs `46px` to `66px`, kickers `14px` to `16px` uppercase)

## Broadcast chrome and safe stage

Fixed `1920x1080` frame, `overflow: hidden`:
- **Progress rail:** `6px` tall across the top edge, filled by `--accent` from `0%` to `100%`.
- **Header (`86px` tall, `88px` horizontal padding):** Left brand dot + document title/scope, center numbered chapter pills (`01 Verdict` .. `0N Plan`, active pill inverted `--ink` bg / `#FFFFFF` text, completed pills bordered), right live `MM:SS / MM:SS` mono timer.
- **Main stage (`902px` tall, `46px 88px 28px` padding):** Vertically centered flex column. Keep total stage height well inside `820px` so nothing approaches the header or caption bar.
- **Caption bar (`92px` tall):** Centered dark pill (`rgba(22, 24, 29, 0.92)`, `#F8F9FA` `22px` text, `max-width: 1560px`) displaying the active beat's narration in 12 to 14 word slices.

Always generate scene kickers via `kickerFor(sc, "LABEL")` so the `01..0N` index stays locked to the active chapter pill.

## Scene archetypes

Choose the visual form that makes the scene's mechanism obvious at a glance. Vary archetypes across adjacent scenes so no two back-to-back scenes look identical.

1. **Verdict hero + KPI count-up strip.** Display serif thesis with one `--accent` span, plain-language lead sentence, and a 3 or 4 column `.g4` card grid whose numbers count up as each beat names them.
2. **Proportional vertical funnel.** 4 or 5 `.g5` step cards (`STEP 01..05`) with animated count-up figures and proportional vertical bars rooted at the bottom (`Math.sqrt(pct / 100)` keeps small tail bars visible while showing the drop-off), plus a bottom summary strip.
3. **Horizontal bar race / allocation breakdown.** Header plus a top-right total readout card, above one full-width card containing stacked horizontal bars that grow left to right with tabular totals and percentages.
4. **Split-screen two-engine comparison.** Two equal `.g2` cards tinted `--bad-bg` vs `--good-bg` with matching metric bar rows so the contrast reads immediately, plus a bottom verification strip.
5. **Asymmetric data-surprise collage.** `1.25fr 1fr` grid pairing one animated SVG vertical bar chart on the left with two stacked high-impact stat cards on the right.
6. **Chart + tiered backtest split.** Left card with a grouped SVG bar chart (e.g., before vs after, unboosted vs boosted); right card with stacked tier rows where eliminated tiers dim down during the cutoff beat and a dark summary banner reveals the net impact.
7. **Forensic metrics + before/after card diff.** Top `.g4` diagnostic KPI strip over a `.g2` red-vs-green concrete example comparison showing the exact artifact that failed beside the exact replacement that works.
8. **Problem diagnosis + live UI mockup.** Left `.subtle` card listing 3 concise failure points (`0.82fr`); right dark-bordered live component mockup (`1.18fr`) whose internal state flips on the target beat (for example, flipping a threshold bar or highlighting a price cliff when the narrator names it).
9. **Sequential playbook grid.** `.g2` 2x2 grid of `STEP 01..04` cards revealing one beat at a time, each with a concise action, concrete mechanism, and bottom `--good` impact line separated by a hairline border.

## Emphasis choreography primitives

`assets/scene_shell.html` exposes beat-aware helpers powered by `manifest.json`:

### 1. Progressive beat reveals

```js
// Returns 0 before beat 1 starts, eases to 1 over 0.45s, stays 1 afterward.
const b0 = beatRev(sc, 0, t, 0.45);
const b1 = beatRev(sc, 1, t, 0.45);
const b2 = beatRev(sc, 2, t, 0.45);
```

Use `beatRev` instead of guessing normalized percentages whenever a scene defines `beats`. The card, bar, or callout enters on the exact frame the narrator begins explaining it.

### 2. Spotlight and dim

```js
const cur = activeBeat(sc, t);
// Map beat index -> which item index to spotlight (null = show all at full clarity)
const focusMap = [null, 0, 1, 2, null];
const focused = focusMap[cur.index] ?? null;
// Apply focusClass(focused, itemIndex) to each card/row/bar group
```

- Active card gets `.is-focused` (`border-color: var(--accent)`, soft accent ring `0 0 0 4px rgba(194, 65, 12, 0.14)`, slight upward lift `-3px`, subtle elevated shadow). Use `.is-focused-good` or `.is-focused-bad` when the spotlighted card carries semantic green or red meaning.
- Sibling elements get `.is-dimmed` (`opacity: 0.40`, `filter: saturate(0.7)`).
- Return `focused` to `null` on an opening overview beat or closing takeaway beat so the viewer sees the full composition cleanly.

### 3. Direct SVG callout annotations

On charts and funnels, annotate the decisive bar or threshold directly in SVG as its beat arrives (`const calloutV = beatRev(sc, 2, t, 0.35)`):
- Draw a horizontal dashed threshold line (`stroke="#B91C1C"`, `stroke-dasharray="6 5"`) with a right-aligned mono label.
- Highlight the decisive bar with a `2.5px` stroke ring or dim non-target bars (`fill-opacity="0.32"`) during the spotlight beat.
- Add a clean callout pill and pointer line (`<line>` + `<circle>` dot) pointing to the exact bar or inflection point.

### 4. Mechanism + example pairing on screen

When a beat explains *why* a number happens, show a short mechanism line or concrete mini-example inside the spotlighted card (or in a bottom takeaway strip revealed on that beat) so visual memory reinforces the spoken explanation. Keep on-screen text scannable: 1 to 2 lines per callout, never a wall of prose.
