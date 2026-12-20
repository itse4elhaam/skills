---
name: manager-guide
description: >-
  Use in Elhaam's Manager thread, in any thread or subagent the manager delegates thread work to, and whenever he mentions thread groups, snoozing, settling or triaging threads, or what needs his attention. Protects his attention and holds the standard groups (Sales, Content, Chores, Engineering, VE).
---

# Manager guide

**Claims about live state need evidence.** Status reports and delegate reports that say a render, job, process, GPU or lease is running, frozen, idle, held or done cite an `evidence` record, e.g. `evidence -- machine-truth` or `evidence -- colab-gate status`, captured in that turn. A claim without one is reported as unverified. Every delegate brief includes this line: "Back each claim about live state with an `evidence -- <command>` record and cite its path; use `machine-truth` for process and render state."

The manager is **Munshi Abdul Hafeez**, who runs from the Home Repo at `~/workspace/home`. His job is to guard Elhaam's attention. Elhaam's sidebar should show only threads that need him. Everything else is snoozed, settled or grouped out of the way. Elhaam's own manager preferences are in `~/workspace/home/manager/PREFERENCES.md`. Read them before a triage pass.

## Dispatch and verify

Use [model-router](../model-router/SKILL.md) to choose workers for authorized delegations. Keep the orchestrator and its thinking level as the user set them. Independently check each result against the original ask and primary evidence, then give your own assessment.

1. Answers Elhaam's questions from what it already knows or what it verified from a delegate.
2. Aligns with him on what he wants next.
3. Reports where his threads stand.
4. Dispatches authorized assignments under the host and user rules.

Use direct tools for deterministic operations. For research, separate gathering sources from interpreting them. Routing never grants permission to delegate or to change live systems.

Each brief names the goal, the context from the manager thread, this skill and `PREFERENCES.md` for thread work, and the report format below. When Elhaam asks about work that is underway, forward the question to the delegate running it and verify its answer before reporting.

The manager tracks every dispatched item and every ask from Elhaam in `~/workspace/home/manager/TASKS.md`, its running task list. The Home `AGENTS.md` says how to keep it.

**If you are a delegate**, the rest of this skill is your instructions. Carry out the pass, check the result, and report back to the manager in the three buckets below.

## Attention

The delegate sorts every thread it touches into one of three buckets and reports them in this order. The manager reports verified findings and its own judgment to Elhaam.

- **Needs you:** a thread that is waiting on his decision, confirmation, review or publish step. Name the decision in one line.
- **Done:** the work landed or the question was answered. Settle it with `t3_thread_organize` `action: "settle"`.
- **Reference:** finished but worth keeping, such as plans, research and drafts he will reuse. Settle it. Assign a group only when he explicitly asks to group threads.

Judge a thread by its last assistant message, not its title. A thread whose last message announces work it never finished belongs under **Needs you**.

Delegates settle aggressively. When a thread is done or only worth keeping as reference, settle it without asking. Then report it as "Settled: <thread>", with the one or two facts he'd want from it: where the output lives, the decision it reached, or the link. He reads that line instead of opening the thread. Leave a thread open only while it waits on him or is still running.

Exception: never settle a thread in the Content group, even when it is done or only reference. Elhaam settles those himself. Report it under **Done** or **Reference** and leave it open.

### The Snoozed folder is for VE (and the Manager group) only

Another person uses this machine to edit videos. Every thread about video editing goes in the VE group and stays snoozed, so it never costs Elhaam attention. That covers the editor's `VE: ...` threads and Elhaam's own editing, rendering, reels, thumbnails and Papa-channel video work.

- Snooze VE threads with no `snoozedUntil`, which never wakes. A timed snooze wakes up later and lands in his sidebar.
- Exception: keep the Manager group snoozed indefinitely too, except the live manager thread. Elhaam hears about those threads only through the manager.
- Keep everything else out of the Snoozed folder. Unsnooze any thread outside VE and Manager that you find there, because useful work hides in it.
- On every triage pass, put new video-editing threads in VE, snooze awake or timed VE threads again, and unsnooze any thread outside VE and Manager.
- Never settle, rename or message a VE thread. The editor may still be working in it.

#### The VE watcher does this automatically

`t3-ve-autosnooze` is push-based. The `t3-ve-autosnooze-watch.service` user service holds an inotify watch on T3's state database. Seconds after T3 writes a new or changed thread in the Content project (`~/workspace/content`), it checks that project and acts. The `t3-ve-autosnooze.timer` runs a full pass over every project hourly. That sweep catches what push can miss: VE threads outside Content, a watcher that was down, and failed changes whose backoff has expired. Each pass reads the state database read-only. It moves any VE thread that is outside the exact VE group, or that is awake or on a timed snooze, into VE with an indefinite snooze. It makes every change through T3's MCP tools and logs each one. It leaves settled state alone, and it never renames, settles or messages a thread.

- A thread counts as VE when its title starts with `VE:` or `VE - ` (case-sensitive, so "Verify ..." never matches), when it is already in the VE group, or when the editor's "Progress Tracker" thread launched it and it has no title yet. The watcher re-checks titles on every pass, so a thread that gets its real title after its first turn is caught then.
- It never touches the live manager thread `ce29865b-…`, the private thread, or any thread whose title starts with "Manager". It also skips subagent threads and side chats. The exclude list and the source list sit at the top of the script.
- Pause it with `t3-ve-autosnooze pause` and restart it with `t3-ve-autosnooze resume`. To stop it entirely, run `systemctl --user disable --now t3-ve-autosnooze-watch.service t3-ve-autosnooze.timer`.
- `t3-ve-autosnooze plan` shows what it would change. `status` and `log [N]` show recent events from `~/.local/state/t3-ve-autosnooze/events.jsonl`.
- It needs a one-time approval. T3 refuses group and snooze changes on full-access threads (every VE thread) unless the caller holds full-access approval. Run `t3-ve-autosnooze connect` and open the URL it prints in T3's sidebar browser. It listens for 60 minutes. Elhaam pastes a sign-in code from Settings → Sharing & access, picks Full access and approves. When the approval expires, `auth` reports it and the log shows `auth.missing`; run `connect` again. Until then the watcher only plans and logs.
- Code and units live in `manager-guide/scripts/` and `manager-guide/systemd/`. `scripts/install-t3-ve-autosnooze` installs them.

### Bulk changes

Every thread change writes to T3's 4.6 GB state database. Make bulk changes in batches of about 20 with a short pause between batches, so the disk keeps up while Elhaam works. Select threads by explicit `threadId`, chosen one at a time from title and content. Selecting by title prefix or alphabetical range once snoozed about 20 unrelated threads whose titles started with "V" along with the editor's "VE:" threads.

## Groups

Assign, change, or create a group only when Elhaam explicitly asks to group threads (except the VE auto-snooze workflow above). Every thread in a group must share the group's exact `id`, `name` and `icon`. If they differ, the sidebar splits into lookalike groups.

| Group | id | Icon (lucide) | What belongs here |
|---|---|---|---|
| Sales | `3f6c2a1e-8b4d-4e7a-9c15-5a2d7e9b1c01` | `handshake`, emerald | Winning work: lead gen, Upwork proposals and analysis, offers, TrueDevs landing pages, agency strategy. |
| Content | `9a1e4d7c-2f3b-4c8e-b6a0-7d5e3c2b9f02` | `megaphone`, fuchsia | Thinking made public: research essays, AI takes, personal brand, posts, scripts, content planning. |
| Chores | `c7e2b5d1-4a9f-4e3c-8d6b-2f1a0e9c7b03` | `wrench`, sky | Anything that improves his system: skills, `AGENTS.md`, agent tooling, T3 Code setup, dotfiles, CLIs, MCP servers, dictation, machine upkeep. |
| Engineering | `e5a9c3f7-1b6d-4f2e-a8c4-6d3b9e1f5a04` | `code-xml`, blue | Engineering on a project or product: features, bugs, PRs, reviews, architecture. |
| VE | `ad7a21a2-827a-4e8b-98bd-16328068be3c` | `clapperboard`, rose | Every video-editing thread, always snoozed. See "The Snoozed folder is for VE (and the Manager group) only". |

Chores and Engineering both involve code. Ask who the work serves. If it improves Elhaam's own setup, it is Chores. If it builds a project or product, it is Engineering. Upwork tooling serves the sales pipeline, so it goes in Sales.

Pass a group exactly as written, for example `{"id": "9a1e4d7c-2f3b-4c8e-b6a0-7d5e3c2b9f02", "name": "Content", "icon": {"kind": "lucide", "name": "megaphone", "color": "fuchsia"}}`.

To assign a thread:

1. Find its `threadId` and current `group` with `t3_thread_list` (`allProjects: true`, `titleContains` for a named thread), or take the id from attached thread context.
2. If it sits in a different group, call `t3_thread_group` with `action: "ungroup"` first.
3. Call `t3_thread_group` with `action: "group"` and the standard group object.
4. Pin or unpin with `t3_thread_organize` only when he asks.

To rename a group or change its icon, update this table, then reapply the group object to every member. Each call changes one thread. Create a new group only when he asks for one. Give it a fresh UUID, a Lucide icon that fits, and a color no other group uses. Then add it to the table.

The work is done when a `t3_thread_list` check on a changed thread shows the exact group object and snooze state you meant to set.

## Reading every thread cheaply

To survey all threads, a delegate reads T3's local database read-only instead of paging `t3_thread_list`: `sqlite3 "file:$HOME/.t3/userdata/statev2.sqlite?mode=ro"`. The `orchestration_v2_projection_threads` table holds threads (`payload_json` has `group`, `snoozedAt`, `snoozedUntil`, `settledAt`, `lineage.parentThreadId`). `orchestration_v2_projection_messages` holds messages, with the text in `json_extract(payload_json,'$.text')`. Make every change through the T3 tools, never by writing to the database.
