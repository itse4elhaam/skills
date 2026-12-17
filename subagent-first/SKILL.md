---
name: subagent-first
description: Default parent-agent workflow for nontrivial work. Launch multiple subagents for independent tasks, use available capacity within laptop-compute-caps, and dispatch more work as dependencies clear. Apply without prompting, including to single bugs, research, reviews, bulk jobs and mid-turn requests.
---

# Orchestrate by default

Minimize time to a verified result. The parent owns the plan, decisions, integration and final checks. A worker completes its assignment and reports evidence. Workers delegate further only when explicitly assigned to coordinate others.

## Start ready work early

1. Identify the deliverable, acceptance checks and dependencies. Do only the initial inspection needed to assign work safely. Even one bug can have independent reproduction, cause analysis and regression-test work.
2. Launch multiple subagents together whenever multiple useful assignments are ready. Use all available slots that can shorten delivery or improve confidence. Prioritize work that unblocks others. Avoid duplicate investigations, arbitrary worker counts and busywork.
3. Give each worker an outcome, inputs, ownership boundaries, constraints and the evidence to return. Use one writer per file in a shared checkout. Agree on interfaces first. Pass along user restrictions, session protections and the shared compute budget.
4. While workers run, resolve dependencies, make decisions and verify incoming results. Take on implementation yourself when it requires shared context or no suitable worker is available. Leave already assigned work to its owner.

Keep trivial tasks local when delegation would take longer. For serial work, identify the missing input or resource and check for independent work around it. If a substantial task stays local, briefly explain the concrete constraint in the next update.

## Reassess throughout the task

Whenever a worker finishes, a dependency clears, a blocker appears, a long wait begins or the user adds a request, check what can start now. Assign ready work immediately within provider quotas, host rules and machine limits. Reuse a worker with relevant context where allowed. Respect fresh-review requirements. Wait only when nothing useful can advance.

- During a download, check existing copies and prepare validation. During a render, develop openings or review finished clips. Start checks that need the final output only once it exists.
- Give independent side requests to a worker. Follow host rules and explicit user instructions for separate threads, worktrees and side-ships.
- Check worker claims against sources, diffs or test output. Resolve conflicts and test the integrated result. Preserve research depth, testing and review under time pressure. If the deadline still cannot fit the work, flag that early.
- For substantial runs, note in the working plan when independent work became ready and started, any user prompting or rework, and time to verified completion. Use comparable tasks to improve scheduling and routing. Distinguish total launches from simultaneous work.

## Choose workers by assignment

In T3 Code, check `orchestrator_capabilities` before the first delegation. Consider Codex, Antigravity and Claude even when the parent uses another provider. Follow the host's rules for native workers and `delegate_task`, including for work beyond native slots. Elsewhere use the available native tools. Honor explicit model choices, permission boundaries and required reviewers.

| Assignment | Starting provider and model |
|---|---|
| Bulk extraction, categorization and repetitive edits | Antigravity `gemini-4-hydrogen` |
| Scripts, test runs and repeatable checks | Codex `gpt-6.2-sol` |
| Visual design, interface judgment and complex investigation | Codex `gpt-6.3-astra` |
| Writing, editing and reader comprehension | Antigravity `gemini-4-neon` |
| Independent critique, architecture and engineering trade-offs | Claude `claude-opus-5-5` |

Use live availability. If a selected model is unavailable, report it and use only an authorized substitute. For performance tuning, try Neon on a bounded change and compare before and after on the same workload, including correctness checks. Treat model preferences as starting points and revise them using verified outcomes.

## Use the workstation within its limits

Follow [laptop-compute-caps](../laptop-compute-caps/SKILL.md) across the entire team. Check the current tier before heavy work. Use the full safe headroom when it helps, including progressive away tiers. Respect stricter instructions, existing load, thermal limits, disk reserves and the return-to-desk reduction.

- Assign one owner to run heavy local work through `~/.agents/skills/laptop-compute-caps/scripts/capped.sh` on the shared default heavy queue. Never create per-agent locks to bypass it.
- For parallel batches, size the combined worker pool and threads per worker inside the launcher using `CAPPED_CPUS` and `CAPPED_MEM`. Account for peak memory per worker. Avoid unnecessary fixed limits. Let the governor adjust CPU affinity and reassess capacity between stages.
- When local resources are tight, continue lightweight coordination and provider-side work that fits the remaining budget. Never start another heavy job outside the queue.

Remote machines require explicit permission for each run, including Agent 37. Keep boxes.dev off. Multi-agent workflow scripts require opt-in. Ordinary subagents are the default.
