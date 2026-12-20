---
name: thread-grouping
description: >-
  Must always apply when organizing, settling, triaging, launching, renaming, snoozing, or cleaning up T3 Code threads. Never group a thread or create a thread group unless the user explicitly asks to group threads.
---

# Thread grouping

Leave every T3 Code thread's group unchanged unless the user explicitly asks to group, regroup, or ungroup threads.

When the user asks to settle, rename, snooze, pin, archive, launch, or clean up a thread, run only the requested action (`t3_thread_organize`, `t3_thread_update`, `t3_thread_launch`) and skip `t3_thread_group`.

## What does not authorize grouping

- Requests to settle, conclude, clean up, triage, rename, snooze, pin, archive, or organize a thread.
- Tool descriptions suggesting how to group loose threads.
- Keeping the sidebar tidy during routine wrap-up or handoff.

## When grouping is requested

Group, regroup, create, or ungroup threads only when the user explicitly asks for that grouping change. When they do, call `t3_thread_group` and follow the standard groups in [manager-guide](../manager-guide/SKILL.md) when applicable.
