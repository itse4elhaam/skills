# GitHub CLI (`gh`) & GraphQL Reference

## Account verification
```bash
gh api graphql --hostname github.com -f query='{ viewer { login } }' --jq .data.viewer.login
```

## Host qualification
Derive `$HOST` when not supplied by a caller:
```bash
REPO_URL=$(gh repo view --json url --jq .url)
HOST=$(python3 -c "import urllib.parse,sys; print(urllib.parse.urlparse(sys.argv[1]).hostname)" "$REPO_URL")
```
Append `--hostname "$HOST"` to every `gh api graphql` call.

## GraphQL rules
1. **Introspect first** when unsure of field names: `gh api graphql -f query='query { __type(name: "PullRequest") { fields { name } } }' --hostname "$HOST"`
2. **Use variables (`-f` strings, `-F` ints/bools/null):** never interpolate shell values into the query string.
3. **Paginate deliberately:** include `pageInfo { hasNextPage endCursor }`; use `--paginate --slurp` only on one verified cursor path.
4. **Mutations:** batch with aliases only after reading fresh IDs.

## PR review field map
- Review bodies: `PullRequest.reviews`
- Inline threads: `PullRequest.reviewThreads` (`isResolved`, `isOutdated`, `comments`)
- Top-level conversation: `PullRequest.comments`
- Author identity: `author { login __typename }`
