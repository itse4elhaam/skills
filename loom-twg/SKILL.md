---
name: loom-twg
description: Loom via Atlassian TWG CLI. Use whenever the user mentions Loom (dictation may mishear it as Lune, Lumen or Loon), searches recordings such as sales calls, checks if a video is uploaded on Loom, inspects Loom videos, transcripts, comments, spaces, or folders, or uploads or manages Loom recordings.
---

# Loom via TWG CLI

Use the installed Atlassian TWG CLI (`twg`) for Loom reads and writes instead of guessing or opening a browser.

## Binary resolution

Resolve the binary in this order:

```bash
TWG="$(command -v twg || { [ -x "$HOME/.local/bin/twg" ] && echo "$HOME/.local/bin/twg"; } || echo "$HOME/.local/share/glint/twg")"
```

On this machine, the verified binary is `/home/elhaam/.local/share/glint/twg` (TWG 1.4.6). Pass `-o json` when parsing output. For flags not listed here, run `"$TWG" loom --help` or `"$TWG" loom <subcommand> --help`.

## Authentication

If a command fails with an auth error, run `"$TWG" whoami` or `"$TWG" doctor`. If no session is active, stop and tell the user to authenticate with `"$TWG" consent && "$TWG" login` (or via RecIt's Connect Loom flow). Never accept Atlassian consent or log in on the user's behalf, and never paste raw credentials or tokens into chat or files.

## Finding videos or checking whether one is on Loom

Use these steps both to confirm an upload and to search recordings by topic, such as sales calls. For a topic search, pass the topic as the title text.

1. **You have a Loom URL, ID, or ARI:** run native GraphQL lookup directly:
   ```bash
   "$TWG" loom video get <id|url|ari...> -o json
   ```
2. **You only have a title or need recent uploads:** query federated videos first without Rovo search:
   ```bash
   "$TWG" videos query --owned-only --since 30d -o json
   "$TWG" videos query "<title>" --owned-only --since 30d -o json
   ```
   A positional argument filters the returned GraphStore metadata locally.
3. **Fuzzy cross-product search:**
   ```bash
   "$TWG" videos query --query "<title>" -o json
   ```
   **Rovo credit limit (`CREDITS_EXHAUSTED`):** `--query` routes through Rovo Search and consumes Rovo credits. If it returns `CREDITS_EXHAUSTED`:
   - Fall back to `"$TWG" videos query --owned-only --since 30d -o json` (without `--query`) and filter locally.
   - If that still does not resolve the video, ask the user for the Loom share URL or video ID and verify with native `"$TWG" loom video get`, which uses the Atlassian GraphQL Gateway and does not consume Rovo credits.
   - Report the `CREDITS_EXHAUSTED` limit explicitly. Never report a video as missing from Loom when search failed on credits.

## Reading videos, transcripts, and spaces

- **Video metadata** (title, owner, duration, views, recorded date, transcript availability; batches multiple IDs):
  `"$TWG" loom video get <id|url|ari...> -o json`
- **General resource lookup** (videos, spaces, workspaces, comments, settings; supports `--transcript preview|full`):
  `"$TWG" loom get <id|url|ari...> -o json`
- **Video transcript** (40-phrase preview by default; add `--full` for the full transcript and `--output-file <path>` for long videos):
  `"$TWG" loom video transcript <id|url|ari> -o json`
- **Video comments:**
  `"$TWG" loom video comments <id|url|ari> -o json`
- **Spaces:**
  `"$TWG" loom space query [--query "<text>"] -o json`

## Uploading and managing recordings

Upload a local recording in one command:

```bash
"$TWG" loom video upload <file> --title "<title>" [--space <space>] [--folder <folder>] [--visibility owner|workspace|public] -o json
```

Gotchas to handle on every upload:

- **Exit code 3 on visibility failure:** visibility is applied after publication. If upload exits with code `3`, the video is already published. Do not upload again; run the printed recovery command or `"$TWG" loom video visibility set <id> --visibility <owner|workspace|public>`.
- **Space-folder placement:** space-folder URLs supply the space automatically, while space-folder IDs and ARIs also require `--space`. Publication can succeed even if space association fails.
- **Processing lag:** a successful upload response returns the share URL before Loom finishes transcoding.
- **Existing videos:** only rename, move, share, change visibility, or delete existing Loom videos when the user asks.
