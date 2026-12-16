---
name: find-culprit
description: Find what inside an agent system caused one specific decision or output, such as a rejected item, a label, a sentence, a tool or model choice, or a skipped step. Use when the user asks why an agent did something, what made it decide that, or which rule, script or input is behind a past run's result.
---

# Find culprit

Trace one decision an agent made back to what in the system caused it, and return the causal **chain** with evidence for every link. Work read-only unless the user asks for the fix.

Work from stored artifacts and transcripts. Re-fetching live data shows today's input, not what the agent saw, and may spend quota or hit rate limits the original run already paid.

## 1. Pin the decision

1. State the decision in one line: which output, from which run, at what time. A label, a rank and an apply call on the same item are three decisions with three different culprits. Explain the one the user asked about, and name the neighbours you are leaving out.
2. Cite the artifact that shows it: the output file and line, the report row, or the message.
3. Pin the **revision in force** at decision time for every repo involved: `git -C <repo> log -1 --format=%H --before=<timestamp>`, with the timestamp carrying an explicit offset (`2026-12-10T22:30:00Z`), since artifacts and git often disagree on time zone. Read code and instructions at that commit with `git show <sha>:<path>`, or confirm the file is unchanged since with `git diff <sha> HEAD -- <path>`. Files outside git (memory, harness config) have only their mtime; note when one changed after the decision.

Done when the decision statement, its artifact and a commit per repo are written down.

## 2. Recover what the agent saw

When the decision came from a past session, read that session's transcript. Find it by searching for a distinctive string from the output, then narrow by time:

- Claude Code: `~/.claude/projects/<project-slug>/*.jsonl`, where the slug is the session's working directory with `/` replaced by `-`. Start with the slug that matches the repo path exactly; looser globs match scratch and worktree projects.
- Codex: `~/.codex/sessions/<YYYY>/<MM>/<DD>/*.jsonl`
- T3 Code: `t3_thread_search`, then `t3_thread_read`

From the transcript, pull:

- the instructions loaded: the system prompt, the entry files, the skills invoked, recalled memory, and hook output
- the tool calls and outputs that lead up to the decision
- the turn where the decision first appears

Tie the artifact to the tool call that wrote it by matching timestamps, since a run may regenerate its output several times. That turn tells you whether the agent relayed a tool's verdict or made the call itself. A relay is an Instruction link that cites the instruction telling the agent to report the result.

Done when you have the cited transcript turn, given as a file and JSONL line or a message id, or a stated reason why no transcript exists.

## 3. Trace the chain

Walk backwards from the decision. Give every link exactly one of four layers:

- **Instruction**: entry files (`AGENTS.md`, `CLAUDE.md`, nested and global copies), skills and the docs they point to, contracts and config that instructions name, memory, hooks and settings, and the harness system prompt seen in the transcript.
- **Code**: scripts, thresholds, filters, constants. Follow each value to where it is defined, not only where it is used.
- **Data**: the record, API response or user message the agent was given.
- **Discretion**: the model's own judgement, where nothing above forced the outcome. Cite the instruction that left the choice open and the input the model most plausibly weighed.

For each link, record the claim, its layer, the evidence as `path:line@sha` with the quoted text or value, and a confidence level:

- **confirmed**: you read the executing path or re-ran it
- **likely**: the evidence agrees, but you did not execute it
- **guess**: the evidence is thin, and you say what would settle it

**Masked causes.** Once you find the guard that fired, read the rest of its sequence: later branches of an `else if` chain, the remaining filters, and duplicate rules in other instruction files. List every guard that would also produce the decision if the first one were removed. User-facing output usually shows only the first guard that fired, so read the code, and when the step can be re-run (step 4), re-run it with the fired guard removed to expose the next one. A decision with several sufficient causes is **overdetermined**. Say so.

**Conflicts.** Note each place where two instructions disagree about this decision. Say which one won and why: precedence, load order, specificity, or recency.

Done when every link carries `path:line@sha` or is marked discretion with its open instruction cited, and every guard in the firing sequence has been checked for masked causes.

## 4. Find the smallest flip

Name the smallest change that would make the system produce the other decision. Say where it belongs: instruction, code, config, or data. The flip must clear every sufficient cause from step 3, not only the first one that fired.

Verify the flip. When the deterministic step can run offline on the stored input, first read its code to confirm it makes no network calls. Then re-run it in a scratch copy with only that one change, and compare the output. Copy the inputs as well as the config, because tools often write next to their inputs. When it cannot be re-run, mark the flip **unverified** and say why. For a discretion link, the flip is an instruction that removes the latitude. Name where it would go and mark it untested.

When the flip clears the asked decision but a neighbouring decision would still block the outcome the user cares about, name that decision.

Then judge the flip. The culprit may be working as intended. Say whether flipping it would cause other decisions to go wrong, and which ones. Leave the system unchanged unless the user asks for the fix.

## 5. Report

Lead with a verdict of one or two sentences: the decision, the culprit, and whether code forced it or the model chose it. Then give:

1. **Chain**: a table with columns #, link, layer, evidence (`path:line@sha`), and confidence, read from the decision back to its root.
2. **Masked causes**, or "none: the decision has a single cause".
3. **Conflicts** between instructions, or "none found".
4. **Smallest flip**: the change, where it belongs, verified or unverified, and its side effects.
5. **Open questions**: each link below confirmed, and what would settle it.

When the user wants the chain explained visually, prefer an inline Mermaid `stateDiagram-v2` unless the user requests another format.
