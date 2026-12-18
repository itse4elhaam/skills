---
name: model-router
description: Use before coordinating subagents, choosing a delegate model or effort, routing research or implementation, or handling worker quota limits. Verify every worker result and give an independent assessment.
---

# Route authorized work

Keep the user's chosen orchestrator and thinking level unchanged. Elhaam normally talks to Neon. Use this skill for workers only. It grants no permission to delegate, fan out, spend extra credits, change providers, or perform live actions. Honor explicit user choices, host restrictions, permissions and required reviewers first. Keep the default service tier. Never enable fast mode.

1. Define one outcome and its acceptance check. Use a direct tool for a deterministic operation. Work locally when delegation is unauthorized or has no benefit.
2. Run `model-route categories`. Classify by the work needed now. Use bounded implementation when the spec and tests determine the change, discretionary implementation for local choices, complex engineering for interacting systems and architecture for design decisions. Separate internet research (collect primary sources and excerpts) from synthesis (evaluate sources and make the recommendation with Neon when available). Use deep analysis for open-ended investigation. Keep critical decisions with the orchestrator even if a worker advises.
3. Check the current host's eligible catalog. In T3 use orchestrator_capabilities according to its once-per-thread rules. Filter disabled models, missing tools, unsupported settings and disallowed cross-provider routes. Match aliases to actual model IDs and provider instances. Include Helium only when explicitly advertised. Never infer that a wrapper shares a direct subscription. Use the default Codex, native Claude and Antigravity Gemini pools only for matching accounts.
4. Pass the eligible aliases, for example `model-route decide --task bounded-implementation --available sol,astra,hydrogen,neon,opus`. Use the selected candidate and its supported worker options through the host's authorized dispatch tool. The provider is a family label, not a host instance ID. A missing effort leaves the setting untouched. Never override a named model silently. Report unavailable choices. Recompute with an updated eligible list only when substitution is authorized. For a reasoning failure, diagnose the cause and reclassify the work instead of retrying blindly.
5. For authorized independent code reviews or Council requests, use `independent-review` or `council` and follow [Council](../council/SKILL.md) with the named Neon, Astra and Opus 5.5 seats. Respect any explicit different membership. Hold the snapshot fixed, keep findings independent, report missing seats and never claim complete coverage for an incomplete round. Do not trigger extra reviews just because a change is shipping.
6. Give workers the goal, boundaries, acceptance checks and evidence to return. Preserve all user safeguards. Check each result yourself against the ask. Inspect diffs and tests for code, sources and calculations for research, rendered output for design, and current authoritative evidence for live state. Investigate disagreements. Correct or reroute unsupported work within authorization. Give your own conclusion, including dissent and remaining uncertainty. Never forward a worker verdict as proof.

## CLI

Python 3 with PyYAML. From the repository root run `safe-install --link --check categories "$PWD/model-router/scripts/model-route" "$HOME/.local/bin/model-route"` and require the verified receipt. The script is also directly callable from the skill directory. Use `python3 -B -m unittest discover -s model-router/tests` for offline checks.

- `model-route status --refresh` reads quota without launching workers. Output shows UTC epoch sample times and remaining percentages. Null means unknown. Codex uses recent local session telemetry (15 minutes), Gemini uses agy-usage JSON, and Claude uses only the existing usage guard's read-only fetch function. No guard check, timer, credential refresh or enforcement. Only aggregate readings are cached for two minutes. Refresh after a reset or quota error.
- `model-route explain --task architecture --available astra,opus,neon` includes the readings and policy thresholds. Omit --available for planning only. An empty list means no eligible worker. The CLI does not discover host permissions.
- `model-route simulate --task complex-engineering --codex 3 --antigravity 0 --claude 28` runs offline. Omitted percentages are unknown.
- JSON is the default. Exit 0 means a recommendation or report, 2 means blocked or invalid arguments. Check Council's complete flag separately.

[policy.yaml](policy.yaml) owns ordering. Fixed routes take the first eligible worker until exhausted, reading only necessary pools. Quota routes use the smallest applicable remaining window per pool. Prefer at least 40%, then at least 20%, then at least 5%, then unknown, then positive below 5%. Break ties by listed order. Never select a known exhausted pool. Unknown is provisional and requires host eligibility. The CLI recommends only and never changes the active conversation.
