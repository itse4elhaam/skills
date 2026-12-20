---
name: meta-fix-review
description: >-
  Meta-fix review before opening a PR that modifies AGENTS.md, CLAUDE.md, CONSTRAINTS.md, or skills, introduces a coding or architecture rule, or fixes a repeat bug, architectural drift, or structural agent mistake.
---

# Meta-fix review

Prose tells an agent what to remember. A mechanical guard stops the mistake when the agent forgets. Run this review before opening any PR that changes agent instructions, introduces a rule, or fixes a repeat failure mode.

## Review procedure

Run these steps in order and hold the PR until step 6 passes.

### 1. Name the failure mode

State the concrete bug, architectural drift, or agent mistake this change prevents. Anchor it to a specific incident, file, or diff instead of a broad intention like "keep code clean".

Done when another engineer can read one sentence and spot a violating diff on sight.

### 2. Build the mechanical guard red-before-green

Check whether a machine can catch the failure mode with a lint rule such as ESLint or Ruff, a TypeScript or Zod contract, a database constraint, a git hook, a CI check, or an automated test. Pick the earliest deterministic layer that blocks the violation before merge.

When a machine can catch it, implement the guard first and add a negative test or deliberate violation. Run the guard against that violation and verify it goes **red** before fixing the violation and turning the suite **green**. A guard that never went **red** on the bad pattern proves nothing.

If no machine check can enforce the rule because it relies only on human judgment, skip steps 3 and 4 and move to step 5.

Done when the guard fails **red** on a deliberate violation and passes **green** with its negative test, or you confirm no deterministic check can catch it.

### 3. Sweep existing violations

Run the new guard across the codebase and fix every live violation it reports so the guard starts at **zero debt**. Fix violations at their source. Add an ignore comment, baseline exception, or suppression only when the user approves a tracked exception.

Done when the new guard passes repo-wide with zero remaining violations and zero unapproved suppressions.

### 4. Pair with concise prose and ledger

Update `AGENTS.md`, `CLAUDE.md`, `CONSTRAINTS.md`, or the relevant skill to point directly to the mechanical guard by file path, rule name, or command. State why the constraint exists and where the check lives. Keep the enforcement rules inside the guard instead of duplicating them in prose. Verify every cited file path and link resolves in the current tree.

Done when the doc, skill, or constraint ledger links to the live guard, every cited path resolves, and no prose rule duplicates the check.

### 5. Use the `[prose-only: <reason>]` escape hatch only for judgment rules

Take this path only when no deterministic check can enforce the rule, such as writing tone, naming taste, or open-ended design tradeoffs. If a static check, type contract, schema, hook, or test could catch it, return to step 2.

Keep the prose concise with valid links and include this marker in the commit message or PR body:

```text
[prose-only: <non-empty reason why no mechanical check can catch this failure mode>]
```

Write a concrete reason naming what requires human judgment so automated meta-fix diff gates pass and reviewers can audit the exception. Reject empty reasons or shortcut excuses such as "too busy" or "quicker in prose".

Done when the commit message or PR body contains a `[prose-only: <reason>]` marker with a specific, non-empty justification tied to step 1's failure mode.

### 6. Pass the completion gate

Open the PR only when one of these two exit states holds:

- **Mechanical guard verified.** You named the failure mode, observed the guard go **red** on a deliberate violation, verified the guard and its negative test pass **green**, swept existing violations to **zero debt**, and linked the live guard from concise prose or the constraint ledger.
- **Prose-only justified.** You named the failure mode, confirmed no machine check can enforce it, kept the prose concise with valid links, and recorded a non-empty `[prose-only: <reason>]` marker in the commit message or PR body.

Do not open the PR until one exit state is complete. Finish any missing step first.
