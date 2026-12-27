---
name: longread
description: "Longread: build a Postplan article, report, audit, brief, plan, or dossier in Elhaam's house reading style. Use whenever producing a Postplan or HTML page meant to be read, an article or write-up \"the way I like it\", or turning research or analysis into a page."
---

# Longread

A longread is one Postplan article Elhaam reads end to end on phone and desktop. It tells one thesis as a story in plain human speech, sources every claim, defines every term on hover, and uses real charts or editorial drawings wherever numbers or analogies carry the argument.

The kit in [assets/template.html](assets/template.html) is the pinned visual world. The pages it came from show it at full size:

- `~/workspace/research/farza-heyclicky-playbook-2026-12-18/notes/farza-heyclicky-postplan.html`: chart in the hero, explorer, your-call picks.
- `~/workspace/research/road-to-asi/notes/2026-12-16-llm-wall.html`: 47-term searchable dictionary and watch cards. Its part labels are the eyebrows the template replaced.
- What a Year of Upwork Bids Taught Me (`postplan download ef6xpuz2qaht`): an article with a multi-page data book behind it.

Other skills own the rest. Follow each at its step:

- `impeccable` in Read mode. The world is pinned to this kit (`#FAF9F5` warm paper, `#121215` dark mode, Newsreader/Inter/JetBrains Mono), so skip the concept seed and world choice and ignore `impeccable detect` warnings for `overused-font` (`Inter`) or `cream-palette`; the craft floor still applies.
- `unslop` for all copy, and `twelve-hour-time` for clock times.
- `~/.agents/skills/neon-review/SKILL.md`, only when Elhaam explicitly asks for a Neon review.
- `postplan-html-default` for checking, uploading and updating on Postplan.

The CLI is `~/.agents/skills/longread/scripts/longread`, written `longread` below (Node, global `playwright`, headless Chrome). `longread --help` lists its commands.

## 1. Ground the story

Read the sources: a research topic's `sources/` and `notes/`, transcripts, posts, data. Done when every claim you plan to make has a source file with a timestamp or heading, every quote is copied word for word from that source, and every inference is marked as yours.

## 2. Outline

Write a plain-text outline before any HTML:

- A headline that states the outcome, and a lead of two or three sentences that tells the story and says what the reader gets.
- The hero visual: the chart or editorial drawing that proves the thesis.
- Three or four parts of two to four chapters. A chapter carries one claim, and its H2 says it.
- For each chapter, its source and its component ([REFERENCE.md](REFERENCE.md) → Components).
- The terms: every word a smart outsider would not know.
- Your call, when the reader has decisions to make: claims to vote on and actions to pick.

Done when every chapter has a claim, a source and a component.

## 3. Build

Run `longread new <page.html> --title "…"` where the work lives. In the research repo that is `<topic>/notes/<slug>.html`, linked from the topic README. Fill every double-brace placeholder, delete the example blocks you don't use, and follow REFERENCE.md for visuals and wiring.

House voice and visuals:

- Story first: what happened, then how, then what it means for the reader.
- Human voice: write like a sharp human explaining at a whiteboard, using concrete analogies and plain speech instead of consultant jargon or textbook prose.
- Real visuals only: every visual is either a quantitative chart where position, length or area encodes real numbers, or an editorial drawing or visual analogy (such as a custom illustration via `image-generator`) whose picture carries the idea at a glance with 1 to 3 word labels at most. Never fake a diagram by stuffing multi-line bullets or sentences into colored SVG boxes; set structured text in HTML components (`ol.steps`, `.row`, `.ba`) or draw an actual physical metaphor instead. See [REFERENCE.md](REFERENCE.md) for chart and illustration rules.
- A number carries its unit, date and source. A caption says where the data comes from and what is missing.
- Data goes in visuals; text gives opinion, analysis and observation (Elhaam, 2026-12-19: "every data should be shown through good visuals"). Put the numbers in bars, stat tiles, timelines or charts, and let the prose say what they mean instead of writing number-heavy sentences or tables of figures. Under each visual, one plain caption line says how sure the finding is (solid, a lean, too few to tell) and why.
- Data books and study pages follow the same rule and must be readable on their own. Start with the short answer, put a question in each heading, and define every term on first use. Leave out file paths, IDs, column names, p-values and placeholders like "(a data file)". He found a data book written as "organised text" unreadable.
- The part that applies the story to the reader says it is your reading, not the source's words.
- A quote points at its moment: a `cite` with a timestamp, or a watch card that opens the video there.
- When the story draws on two or more videos, add a playlist chapter near the end: `.row` items in watch order, each linked at its best minute, with its length and one line on what the reader gets. Add one link that plays them all (`https://www.youtube.com/watch_videos?video_ids=ID1,ID2`; it starts every video at 0:00, so say so). The article still carries what each video says, so the reader can skip the videos (Elhaam, 2026-12-24: "Would've preferred stuff from this to be here" and "In future would want things to be a part of the longread").

## 4. Verify

- Run `longread check <page.html>` until it prints READY. It covers script errors, sideways scroll, text under 11px (including text inside scaled charts), chart label overlaps, text-in-box SVG warnings, illustration load/alt/compression checks, undefined terms, broken anchors, Postplan-blocked features, and whether terms, the explorer, the theme and saved answers work.
- Run impeccable `first-viewport <file-url> --thesis '#heroChart' --action 'a.btn-primary'`, adding `--figures-supplied` when the numbers come from sources, and `detect`. The Inter finding is the pinned kit; leave it.
- Look at the page at 390 and 1440 wide, in light and dark. Confirm every visual is a real data plot or an editorial drawing (no text-stuffed SVG boxes) and that raster illustrations stay crisp, legible in dark mode, and within Postplan's byte limit.
- Hand the page to a fresh agent for impeccable's finish review.

Done when check prints READY with no unaddressed visual warnings, first-viewport passes, and every material finish-review finding is fixed or declined with a reason you can state.

## 5. Publish

Publish through `postplan-html-default`. When Elhaam explicitly asks for a Neon review, `longread extract <page.html>` prints the reading-order text to send it.
