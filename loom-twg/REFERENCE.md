# Loom TWG CLI Reference

Binary resolution:
```bash
TWG="$(command -v twg || { [ -x "$HOME/.local/bin/twg" ] && echo "$HOME/.local/bin/twg"; } || echo "$HOME/.local/share/glint/twg")"
```

## Finding videos
- By URL / ID / ARI (native GraphQL, no Rovo credits): `"$TWG" loom video get <id|url|ari...> -o json`
- Recent owned uploads (filtered locally): `"$TWG" videos query ["<title>"] --owned-only --since 30d -o json`
- Fuzzy cross-product search (uses Rovo credits): `"$TWG" videos query --query "<title>" -o json`

## Reading videos, transcripts, comments & spaces
- Metadata: `"$TWG" loom video get <id|url|ari...> -o json`
- General resource (`--transcript preview|full`): `"$TWG" loom get <id|url|ari...> -o json`
- Transcript (add `--full` and `--output-file <path>` for long videos): `"$TWG" loom video transcript <id|url|ari> -o json`
- Comments: `"$TWG" loom video comments <id|url|ari...> -o json`
- Spaces: `"$TWG" loom space query [--query "<text>"] -o json`

## Uploading & visibility recovery
- Upload: `"$TWG" loom video upload <file> --title "<title>" [--space <space>] [--folder <folder>] [--visibility owner|workspace|public] -o json`
- Visibility recovery after exit code `3`: `"$TWG" loom video visibility set <id> --visibility <owner|workspace|public>`
- Note: space-folder IDs/ARIs also require `--space`; share URL returns before transcoding finishes.
