# Postplan reference

Load the section `SKILL.md` names when that step is active.

## Run the CLI

Use `postplan` if it is on PATH. Otherwise use `npx -y postplan@latest`
(or `bunx postplan@latest`, `pnpm dlx postplan@latest`). A runner failure
(missing npx, npm registry DNS errors, engine conflicts) is not a Postplan
failure: try another runner, and report it as a runner problem.

## Service rules (Postplan enforces these)

`postplan check` is the source of truth for limits and capabilities. These are
the rules behind its errors.

- **Size**: one upload has one byte limit, and `check` reports it. When a page
  is over the limit, tell the user and split it into linked pages. Keep every
  requested section and all evidence.
- **JavaScript** (signed-in uploads only): inline classic or `type="module"`
  scripts, and inline handlers such as `onclick`. Scripts run in a sandbox with
  no storage, cookies, network requests, workers, or `alert`/`confirm`/`prompt`.
  Keep state in memory or in `location.hash`. Put data in a
  `<script type="application/json">` block. Links with `target="_blank"` work.
- **Assets**: images, video, audio, and fonts load from any https or data:
  URL; stylesheets load from any https URL. Postplan hosts only HTML, so a
  local file such as `chart.png` will not load: upload it first (for example
  with the `file-upload` skill) and use the returned https URL.
- **Blocked**: external scripts (`<script src>`), forms, iframes, embeds,
  objects, `javascript:` URLs, and meta refresh.
- **Privacy**: no secrets, tokens, private URLs, or local filesystem paths.

## Multi-page documents

Put the pages in one folder with an `index.html`, link them with relative
paths (`href="details.html"`, `href="docs/"`), and upload the folder:
`postplan upload ./report --json`. Each page is self-contained: inline its CSS
and JavaScript. Multi-page uploads need sign-in.

## Stable URLs

Re-uploading the same absolute path on the same machine updates the same page.
For a page that will be updated from other machines or other file paths, give
it a custom URL: `postplan upload <path> --slug q3-plan` publishes at
`https://q3-plan.postplan.dev`, and the same slug always updates that page.
To move an existing page to a custom URL, add `--draft <draft-id>`. Custom URLs
need the `custom-urls` flag (`check` shows `customUrls`);
`postplan check --slug <name>` shows whether a name is free. Use `--new`
(without `--draft` or `--slug`) only when the user wants a separate page.

To edit a published page you do not have locally, run
`postplan download <url> --json`. It writes a new file and prints the
`uploadCommand` that publishes your edits. For a draft on your account, that
command updates the same page.

## UI mocks

When the ask is for variants to choose from ("make 5 mocks"):

- Render each variant as a real styled block, not a description of one.
- Label them `A`, `B`, `C`... so the user can reply with one letter.
- Lay them out for comparison, side by side or in clear sequence.
- Keep one file across rounds so the URL stays stable.

## Opening pages

Postplan only prints URLs. Report the URL to the user and leave opening it to
them; say the page is published, not that it was opened.

## Readiness and receipt

Before building a large, interactive, multi-page, or custom-URL page, run `postplan check --json` for the account, upload limit, and `capabilities`. Uploads need an account: on a sign-in error, ask the user to run `postplan auth login` before you build the page. Read the upload exit code directly; do not pipe it through `tail` or `head`. The page is published only when you hold a receipt with `"ok": true`. To update it later, run the receipt's `updateCommand`.
