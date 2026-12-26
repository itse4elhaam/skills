---
name: github-cli
description: Use for every GitHub read or write (repos, issues, PRs, reviews, comments, checks). Uses `gh`, never the GitHub connector, and `gh api graphql` for structured data.
---

# GitHub through `gh`

- **CLI only, never connector:** Use `gh` for every GitHub read and write. Never fall back to the GitHub connector (wrong account). Carry this rule into delegated work.
- **Verify account before writing:** Before the first write on a host, confirm the active `gh` login (`itse4elhaam` on `github.com` unless asked otherwise). Stop and report if auth differs or fails.
- **GraphQL first for structured data:** Use `gh api graphql` (always with `--hostname`) for nested/graph data (PR review threads, reviews, comments, checks); use flat `gh` subcommands for simple operations. Pass multiline bodies via `--body-file`.
- **Discover syntax progressively:** Run `gh <subcommand> --help` or read [REFERENCE.md](REFERENCE.md) for GraphQL host qualification, variables, pagination, and field maps.
