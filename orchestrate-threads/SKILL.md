---
name: orchestrate-threads
description: Coordinate multiple T3 Code threads without flooding them or dropping requirements. Use when driving or monitoring several top-level threads via t3_thread_send.
---

# Orchestrate threads

Keep cross-thread traffic low, exact, and verifiable. One bad coordinator message multiplies across every active thread.

## Sending instructions

- **Quote the user verbatim.** Copy the user's exact constraint and link the canonical file or asset path. Paraphrasing drops load-bearing details like approved photos, exact numbers, or holds.
- **Send each rule once per thread.** Track which thread already received a rule before calling `t3_thread_send`. Batch related updates into one message instead of dribbling follow-ups.
- **Keep status chatter out of owner threads.** Owner threads receive only actionable work or blockers that change their output. Write progress summaries in the coordinator thread, not inside worker threads.

## Waiting and checking progress

- **Verify the artifact, not the reply.** When a worker thread produces a file, check the file on disk and its size or hash directly instead of waiting on a stalled chat summary.
- **Bound every wait.** Give every polling or wait loop an explicit timeout. When a thread stalls past the timeout, inspect its state or artifacts on disk and either unblock it once or report the stall.

## Reporting status

- Open every status reply with three facts: **done vs. left**, **ETA**, and the **current blocker** (or "none").
- Link every thread by its verbatim `t3-thread://` link so the user can jump straight to it.
