---
name: subagent-first
description: Default execution mode. Decompose work and fan out to parallel subagents before acting, even when the user never mentions subagents. Apply by default on any prompt with two or more independent or parallelizable parts, a research-and-implementation split, multi-source or cross-repo research, mechanical bulk, speed or deadline pressure, or a mid-chat side ask. Routes each subagent to the right model.
---

# Subagent first

The goal is the most work at the highest quality in the least wall-clock time. Parallel subagents are the default execution mode, not an opt-in.

## Fan out by default

Before running tools on a non-trivial turn, decompose the request into independent parts and launch a subagent for each part in one turn. Apply this by default without waiting for the user to ask for subagents when a prompt has:

- two or more independent tasks, files, or components
- a research-and-implementation split, or parallel research tracks across separate directories, repos, or sources
- mechanical work that splits into batches
- a tight deadline or request to move faster
- a side ask added mid-chat

Work on what needs you while they run. Check each result against the code or output before you report it. A subagent's summary is a claim until you verify it.

Done when every independent part has its own subagent or a stated reason to stay in your context.

## Stay single-context only when

A subagent costs a brief that drops detail and a result you have to check. Skip fan-out and stay in your own context only when:

- the whole turn takes a handful of tool calls
- each step strictly needs the previous step's output
- the work rests on one shared, evolving understanding, such as a delicate refactor or a single chain of reasoning
- the machine is already near the caps in `laptop-compute-caps`, 50% CPU and 70% RAM

## Under clock pressure

Answer speed requests and tight deadlines by parallelizing execution with subagents and batched reads or builds. Keep full research depth and carry those findings into the build, never cutting research or abandoning findings to beat the clock.

Research is load-bearing. Spend most of the time budget on research when needed to pick the right direction. Spending 9 of 10 minutes on research beats 1 minute of shallow research followed by 9 minutes building the wrong thing.

If thorough research and solid execution still will not fit inside the stated clock after parallelizing, say so early instead of quietly lowering craft.

## Route by work type

Check what is available before the first delegation. In T3 Code, call `orchestrator_capabilities` and follow the host's rules for native subagents and `delegate_task`. In other harnesses, use the native subagent tool and route among the models it exposes.

| Work | Provider / model |
|---|---|
| Mechanical work: bulk edits, script runs, structured extraction, repeatable verification | `codex` / `gpt-6.2-sol` |
| Engineering judgment: architecture, hard trade-offs, deep code or strategy analysis, high-stakes writing | `claudeAgent` / `claude-opus-5-5` |
| Visual taste: design and UI direction, HTML, aesthetic critique, media and creative review | `antigravity` / `gemini-4-neon` |

These are the defaults as of 2 Dec 2026. When the live capabilities listing disagrees, the listing wins. If a routed provider or model is unavailable, say so and let the user pick the substitute.

Give mixed work to the model that fits its hardest part. Brief each subagent with the goal, the files or sources it owns, what you have ruled out, and the output you need back.

## Side asks in chat

When the user adds an extra task to a chat turn, hand it to a subagent so the main thread stays fast and on its task. Launch a standalone thread only when the user asks for one, or when the work lives in another repo that host isolation rules keep a subagent out of. When `side-ship` triggers, its standalone-thread default wins.

## Guardrails

- Fan-out means local or provider-API subagents. Remote compute needs Elhaam's explicit yes for each run, including `isolation: "remote"` and Agent 37. boxes.dev stays off.
- Heavy local work inside any subagent still runs through `laptop-compute-caps`.
- Multi-agent workflow scripts still need the user's opt-in. Plain subagents do not.
