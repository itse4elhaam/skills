---
name: longread
description: "Longread: write a long-form article as a Postplan page in Elhaam's reading style, with dotted terms that define themselves on hover, inline SVG charts, deep dives, watch cards and a your-call answers box. Use when asked for a Postplan or page to read, an article, dossier or deep dive, or to turn research into a readable page."
---

# Longread

A longread is one Postplan article Elhaam reads end to end on phone and desktop. It tells one thesis as a story, sources every claim, defines every term on hover, and draws a visual wherever a number carries the argument.

The kit in [assets/template.html](assets/template.html) is the pinned visual world. The pages it came from show it at full size:

- `~/workspace/research/farza-heyclicky-playbook-2026-12-18/notes/farza-heyclicky-postplan.html`: chart in the hero, explorer, your-call picks.
- `~/workspace/research/road-to-asi/notes/2026-12-16-llm-wall.html`: 47-term searchable dictionary and watch cards. Its part labels are the eyebrows the template replaced.
- What a Year of Upwork Bids Taught Me (`postplan download ef6xpuz2qaht`): an article with a multi-page data book behind it.

Other skills own the rest. Follow each at its step:

- `impeccable` in Read mode. The world is pinned to this kit, so skip the concept seed and world choice; the craft floor still applies.
- `unslop` for all copy, and `twelve-hour-time` for clock times.
- `~/.agents/skills/neon-review/SKILL.md`, the gate before the page leaves the machine.
- `postplan-html-default` for checking, uploading and updating on Postplan.

The CLI is `scripts/longread` (Node, global `playwright`, headless Chrome). `scripts/longread --help` lists its commands.

## 1. Ground the story

Read the sources: a research topic's `sources/` and `notes/`, transcripts, posts, data. Done when every claim you plan to make has a source file with a timestamp or heading, every quote is copied word for word from that source, and every inference is marked as yours.

## 2. Outline

Write a plain-text outline before any HTML:

- A headline that states the outcome, and a lead of two or three sentences that tells the story and says what the reader gets.
- The hero visual: the one chart that proves the thesis.
- Three or four parts of two to four chapters. A chapter carries one claim, and its H2 says it.
- For each chapter, its source and its component ([REFERENCE.md](REFERENCE.md) → Components).
- The terms: every word a smart outsider would not know.
- Your call, when the reader has decisions to make: claims to vote on and actions to pick.

Done when every chapter has a claim, a source and a component.

## 3. Build

Run `scripts/longread new <page.html> --title "…"` where the work lives. In the research repo that is `<topic>/notes/<slug>.html`, linked from the topic README. Fill every double-brace placeholder, delete the example blocks you don't use, and follow REFERENCE.md for charts and wiring.

House voice:

- Story first: what happened, then how, then what it means for the reader.
- A number carries its unit, date and source. A caption says where the data comes from and what is missing.
- The part that applies the story to the reader says it is your reading, not the source's words.
- A quote points at its moment: a `cite` with a timestamp, or a watch card that opens the video there.

## 4. Verify

- Run `scripts/longread check <page.html>` until it prints READY. It covers script errors, sideways scroll, text under 11px (including text inside scaled charts), chart label overlaps, undefined terms, broken anchors, Postplan-blocked features, and whether terms, the explorer, the theme and saved answers work.
- Run impeccable `first-viewport <file-url> --thesis '#heroChart' --action 'a.btn-primary'`, adding `--figures-supplied` when the numbers come from sources, and `detect`. The Inter finding is the pinned kit; leave it.
- Look at the page at 390 and 1440 wide, in light and dark.
- Hand the page to a fresh agent for impeccable's finish review.

Done when check prints READY, first-viewport passes, and every material finish-review finding is fixed or declined with a reason you can state.

## 5. Review and publish

`scripts/longread extract <page.html>` prints the reading-order text for the Neon review. Run the review, then publish through `postplan-html-default`. Any edit after Neon passes means `check` and Neon again.
