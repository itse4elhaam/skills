# Longread reference

Markup for every component is in [assets/template.html](assets/template.html), each block under an HTML comment that names it. This file says when to reach for each one and records the behaviour no file shows by itself.

## Components

| Component | Use it for | Hook |
|---|---|---|
| Rows | Label and explanation pairs. With `b.date`, a timeline | `.row` inside a plate |
| Bars | Two to six numbers to compare. Width is the value as a share of the largest | `.bar` + `.track i` (`.acc` for the one that matters) |
| Steps | A process in order | `ol.steps` |
| Formula | A short rule set worth remembering | `ol.formula` |
| Teardown | A video or text walked through beat by beat, with timestamps | `.plate.script .row` |
| Before and after | A view or number that changed | `.ba` |
| Note | The one caveat a reader must not miss. At most one per chapter | `.note` |
| Deep dive | Detail only some readers want. The summary says what is inside | `details.deep-dive` |
| Watch card | A moment in a source video | `aside.watch-card`, link with `&t=<seconds>s` |
| Quote | Exact words, with source and timestamp | `blockquote > cite` |
| Chart | A quantitative story over time or across items | `figure.diagram > .chart-wrap` with two SVGs |
| Illustration | A concept, mechanism or physical analogy drawn as art | `figure.diagram > img` (compressed WebP or JPEG data URI) |
| Explorer | Events tied to chart markers, read one at a time | `.ex-dot`, `.ex-btn`, `#exReadout`, `#exData` |
| Your call | Claims to vote on, actions to pick, notes, copyable answers | `.thesis-item`, `.pick`, `.answer` |
| Dictionary | Every dotted term, defined in plain English | `#words .gloss-item`. Keep the search box above about 15 terms |
| Data book | Twenty or more tables or study pages behind the article | Separate pages in a folder upload with a pager. Example: `postplan download ef6xpuz2qaht` (What a Year of Upwork Bids Taught Me) |

Parts open with a hairline and an italic sentence whose first words are the part name in bold. Labels stacked above a heading are banned by the craft floor, and `longread check` fails them.

## Visuals

Every visual earns its space as one of two things: a **quantitative chart** where position, length or area encodes real numbers (plotted curves, scatter or log plots, proportional bars, timelines), or an **editorial drawing** that turns an idea into a visual analogy the reader grasps at a glance.

Never build an SVG diagram out of colored rounded rectangles stuffed with multi-line bullets or sentences (such as "Rung 1 / Rung 2 / Rung 3" or "Lane 1 / Lane 2 / Lane 3" card stacks). When the material is structured words rather than numbers or a visual metaphor, set it in the kit's HTML components (`ol.steps`, `.row`, `.ba`) or draw an actual physical analogy instead. `longread check` warns on SVGs that pack multi-line or bulleted text into card boxes.

### Quantitative charts

- **Hero first.** The chart or drawing that proves the thesis sits inside the hero, under the lead, so it shows on the first screen at 390 and 1440 wide.
- **Two drawings.** Each chart has a wide SVG (`svg.cw`, viewBox about 640 wide) and a phone SVG (`svg.cn`, viewBox about 340 wide). CSS swaps them at 720px and caps the phone one at 420px. SVG text scales with the viewBox, so a wide chart squeezed onto a phone renders 12px labels at about 6px. The design detector can't see that. `longread check` measures rendered SVG text and fails anything under 11px.
- **Computed coordinates.** Map data with a linear scale in a few lines of script and paste the results. Points placed by eye drift from the data.
- **Area encodes value.** When circle size stands for a number, make the radius proportional to the square root of the value. Then 3.8M reads larger than 3.0M.
- **Labels by their own point.** Put each label nearer its own point than any neighbour, and clear of the line. Fix every overlap `longread check` reports at 390.
- **Markers.** Numbers sit below the circles, so the smallest circle still reads. Each marker has a transparent `rect.hit` so a tap lands, and its dotted guide line ignores the pointer.
- **Words for the data.** Every SVG has a `title` and a `desc` listing the data in words. The figcaption says where the numbers come from, what is missing, and the as-of date.
- `.c-line` draws itself once when it scrolls into view, and stays still for reduced motion.

### Editorial drawings and analogies

- **Draw a real scene.** Commission custom pen-and-ink, watercolor or clean editorial illustrations (for example via `image-generator`) that depict a physical metaphor for the mechanism or argument. Let the scene carry the idea at a glance.
- **Minimal labels.** Keep text inside the artwork to 1 to 3 word labels at most, or none at all. Put explanations and takeaways in the prose and `figcaption`.
- **Compress for Postplan.** Convert raster artwork to WebP or JPEG (`data:image/webp;base64,...` or `data:image/jpeg;base64,...`) sized for the reading column (about 740px wide, 2x at most) so the whole HTML page stays well under Postplan's 4 MiB upload limit.
- **Light and dark readability.** Place the `<img>` inside `figure.diagram` with descriptive `alt` text and a `figcaption`. The template frames illustrations on a warm paper plate and softly dims them in dark mode so ink drawings stay legible without white-box glare; inspect both themes before publishing.

## Behaviour wiring

- **Terms.** `<button class="term" data-key="x">` shows the `#words` entry whose `dt` text equals `x`, ignoring case. A mouse opens it on hover; a tap or keyboard focus pins it; Escape or a click elsewhere closes it.
- **In-page links** use `<a href="#id" data-jump>`. They scroll without rewriting the hash, which holds the reader's answers.
- **Your call** state lives in the hash as `#s=<votes>&p=<picks>&n=<notes>`, so a copied link carries the answers. Each `.thesis-item` takes a `data-short` label for the copied text. `.answer[data-title]` heads it. Every `data-p` is unique. The topbar's primary button points at this chapter when it exists.
- **Explorer.** `.ex-dot` markers in both SVGs and `.ex-btn` buttons share `data-i`. `#exData` is a JSON array in the same order: `when`, `title`, `body`, optional `href` (public https) and `link` (link text).
- **Navigation.** The sidebar and mobile chapter lists match. The sidebar starts hidden and the progress bar tracks scroll.

## Postplan limits

Postplan serves one HTML file, or a folder for multi-page drafts. It allows inline scripts and blocks external scripts, iframes, forms, storage and fetch. Images must be https URLs or compressed data URIs. The whole upload stays under the byte limit `postplan check --json` reports (4 MiB). The sources section lists public URLs only, never local paths or private links.

## Neon text

When Elhaam asks for a Neon review, `longread extract` gives it the reading-order text from one 1440px viewport. Chart labels appear once, from the visible SVG; a naive walk of the DOM reads each chart twice. Explorer readouts are listed, and deep dives are open.
