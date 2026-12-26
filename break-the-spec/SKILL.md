---
name: break-the-spec
description: Mandatory before coding, designing a pipeline, or splitting a feature into tickets or subagents (including mid-thread pivots into building). Skip only for trivial one-file fixes.
---

# Break the spec

Dissect the proposed solution before writing code or launching builders, so spec bugs never ship.

1. **Surface hidden assumptions:** Walk the decision trees and logical pathways of the proposed solution. For each assumption holding it up, ask: *what if it is false?*
2. **Dry-run every seam (including production scale & ordering):**
   - Trace positive, negative, and boundary cases across module/step seams.
   - Check **production scale, timeouts, and cost/ordering math** (e.g., 60–120 min production workloads vs. 1-min demos; cheap steps before expensive ones).
3. **Align on scope:** Present the loopholes and failing edge cases to the user and confirm which are in scope now vs. deferred.
4. **Lock into tickets/prompts (zero handoff drift):** Fold every agreed invariant into the live todo list and—before launching subagents or splitting PRs—verify every agreed edge case explicitly appears in a child brief/ticket.

Goal: eliminate spec-level rework between requirements and shipping.
