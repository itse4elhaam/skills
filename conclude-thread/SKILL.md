---
name: conclude-thread
description: "Finish the thread's work end to end: commit, push, merge, sync, wire up the live copy, give a receipt, then settle the thread"
disable-model-invocation: true
---

Finish the thread's work so the user can mentally forget that this thread existed.

Invoking this skill authorizes finishing the thread's own work end to end: commit what is uncommitted, push, merge the thread's open PRs, pull the merged default branch into the live checkout while carrying unrelated local changes through intact, and complete every task-relevant symlink, wiring, install, or activation step needed for the result to be live. The scope is the work this thread started or was asked to do.

Natural-language wrap-up requests carry the same full end-to-end authorization. When the user asks to get everything done in the thread, do the deeds, or create, ship, merge, symlink, and wrap up, treat that as authorization for the full chain above. Any hold the user stated in the thread and has not lifted still stands: "don't merge", "draft only", a named finalizer, or a release condition. Finish everything up to the hold and name it in the receipt.

When launching a `side-ship` or delegated task from an end-to-end request, carry that full mandate into the worker's brief: PR, merge, local sync, symlinking, and every task-relevant activation and verification step.

Before closing, reconcile the current requests against what was delivered. Keep corrections and superseded requests straight. Distinguish implemented, verified, merged, installed and actually running; one does not prove the next. Reuse the task list rather than creating another report.

Run the relevant final checks before merging, and verify the active revision afterwards. If a consequential decision remains unresolved, name it and finish the independent work.

Give a short receipt: what the user can now do, the material proof, and any remaining gap or hold. Passing tests alone is not proof that the requested outcome is active.

Then self-settle the thread using the host's thread tool. A read-only investigation can finish and settle without inventing merge or deployment work.
