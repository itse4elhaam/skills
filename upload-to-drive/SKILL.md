---
name: upload-to-drive
description: Use whenever the user asks to clear up local space or move files to Google Drive.
---

# Upload to Drive

Use `rclone` (remotes `gdrive:` and `content:`) instead of the Google Drive MCP. Discover exact flags via `rclone --help` / `rclone <cmd> --help` or read [REFERENCE.md](REFERENCE.md).

- **Upload safely:** Always use `copy` or `copyto` wrapped in `timeout` (never `sync` or `move`, which delete without confirmation).
- **Verify before proposing deletion:** Compare hashes/sizes on Drive first; propose local deletions only for verified files and delete only after user confirmation.
- **Boundaries:** Leave existing Drive files and folders outside `~/Videos/editing/` untouched unless asked. Only share links for files uploaded in this task or named by the user, and warn that `rclone link` makes files public-by-link. Never paste `rclone config show` output (contains tokens).
- **Client ID notice:** Mention rclone's 2026 shared `client_id` retirement notice once per session.
