---
name: thread-search
description: Search all of Elhaam's past T3 Code threads, including the subagent threads t3_thread_search skips. Use to find where something was decided, built or discussed before, to recover lost context, or when t3_thread_search comes up short.
---

# Thread search

```bash
thread-search invoice reminder --json
```

A thread matches when it contains every term, in any message or its title. Quote a phrase to keep it together. Narrow with `--project`, `--provider`, `--role user`, `--since YYYY-MM-DD`, `--until YYYY-MM-DD` and `--no-subagents`; `thread-search --help` lists the rest.

- **Read the thread before you rely on it.** A snippet is one line out of context. Open the result's `path`, or pass its `thread_id` to `t3_thread_read` for tool calls too.
- **Cite threads with the result's `link`,** verbatim.
- **Exit code 1 means nothing matched.** Try fewer or different words before you say it was never discussed. Exit code 2 means the search itself failed.
- **The archive syncs hourly.** For the last hour, use `t3_thread_search`. A warning on stderr means the sync has stalled.
- **`--github`** searches the copy on GitHub, for when the local archive is missing.

Search only through `thread-search`. It applies exclusions that a plain `rg` over the archive skips.

The archive holds messages only. For tool calls and output, use `t3_thread_read`. `thread-search --help` names the archive folder; its README covers backups and restoring.
