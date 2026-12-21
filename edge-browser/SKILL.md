---
name: edge-browser
description: Read Elhaam's running Microsoft Edge fast with the `edge` CLI - open tabs, links, history, bookmarks, downloads, cookies, logged-in page fetches - and open URLs or files in Edge. Use whenever he says "edge browser", "in Edge", "from Edge", "my tabs", "my history", asks to open something in Edge, or needs a site's Edge login for an agent or T3 Code's sidebar browser.
---

# Edge browser

`edge` (on PATH, `scripts/edge`) reads Edge's own profile files, so it never takes focus, restarts Edge or needs a debugging port. Chromium 136+ ignores `--remote-debugging-port` on the default profile, so don't try DevTools on his main Edge.

| Need | Command |
|---|---|
| What's open right now | `edge tabs [filter]`, `edge tabs --urls`, `--json` (window, workspace, active tab) |
| Find a page he saw ("search Brian in Edge", "when did I open claude.ai") | `edge history "words" --since 3h -n 20` |
| Bookmarks / downloads | `edge bookmarks [words]`, `edge downloads [words]` |
| Read a page as him (logged in) | `edge fetch URL` (text), `--links`, `--raw` |
| Cookies for a script, curl or Playwright | `edge cookies DOMAIN --out FILE --format json\|playwright\|netscape\|header` |
| Open a link, Drive render, PR, local HTML or file for him | `edge open URL_OR_PATH...` (new tabs in his running Edge; `--window` for a new window) |
| Another profile | `-p "Profile 2"` or `-p "Profile 1"` (`edge profiles`) |

## Rules

- Prefer `edge` over hunting through `~/.config/microsoft-edge` by hand.
- Cookies: one named domain per call. Without `--out`, `edge cookies` prints names only. Write values to a 0600 file in the session scratchpad and delete it when done. Never paste cookie values into chat, logs, commits or other services. Saved passwords are out of scope.
- `edge fetch` gets the server-rendered HTML only. For JS-heavy apps, export cookies to Playwright, or use T3's sidebar browser.
- **T3 Code sidebar login:** agents can't inject cookies into the sidebar. Ask Elhaam to use the sidebar browser's own **Import from Edge** option. The `msedge` keyring alias it needs is already set up.
- `edge tabs` reads the newest session file. Edge writes it within seconds, so a tab opened moments ago may be missing.
- Closing, restoring or moving Edge windows across workspaces is `restart-edge-sessions` / `desktop-recovery`, not this CLI. Close or restart Edge only when he asks.
- Logs: `~/.local/state/edge-cli/edge.log` (commands and counts, never values).
