---
name: no-solo-ci
description: Keep lint, typecheck, test, and build checks local on solo repositories instead of adding GitHub Actions or other cloud CI. Use before creating or editing .github/workflows/* or any cloud CI pipeline, or when setting up automated verification for a repo.
---

# No solo CI

Run lint, typecheck, test, and build checks locally on solo repositories. Never create, modify, or ship cloud CI workflows (`.github/workflows/*`, `.gitlab-ci.yml`, `.circleci/*`, `azure-pipelines.yml`, `bitbucket-pipelines.yml`, `Jenkinsfile`) unless the repository has commits from more than one human author or the user explicitly overrides for that specific repo.

## Check contributor count first

Before touching any cloud CI file, inspect the repository's authors:

```bash
git shortlog -sne --all
```

Count distinct human contributors:

- Treat an uninitialized or zero-commit repository as `0` authors (solo).
- Collapse duplicate emails or names that belong to the same person.
- Exclude bots and automated identities (such as `[bot]`, `github-actions`, or `noreply@anthropic.com`).

## Decision rule

1. **Solo (`<= 1` distinct human author).** Refuse to create or modify cloud CI files and do not burn hosted runner minutes on lint, typecheck, test, or build checks. Run every verification command locally on the machine instead. If the user wants automatic enforcement, set up local git hooks (`.githooks/` or `setup-pre-commit`) rather than a hosted workflow.
2. **Team (`> 1` distinct human author).** Cloud CI is allowed. Still run checks locally before pushing so hosted runners are not used as a scratchpad.

## Explicit override

Only create or edit cloud CI on a solo repo when the user explicitly asks for hosted CI on that specific repo (for example, a deployment workflow or tag release pipeline). A generic ask such as "add CI", "set up automated checks", or "make sure tests run automatically" is not an override. Fulfill it with local scripts or local pre-commit hooks and state plainly that cloud CI was skipped because the repo is solo.
