---
name: show-me
description: Default to inline Mermaid stateDiagram-v2 for explaining flows, state machines, and system workflows instead of HTML. Also handles explicit inline T3 Code HTML renders (with Mermaid v11 handDrawn Excalidraw styling); full HTML reports route to postplan-html-default.
---

Honor the user's requested format.

## Default format by task

1. **Explaining a flow, workflow, state machine, lifecycle, or routing path:** Emit a concise inline Markdown Mermaid `stateDiagram-v2` block directly in chat. Use `sequenceDiagram` when message order across actors is the point, or `flowchart` for branching data pipelines. Skip HTML and Postplan unless the user asks for an HTML page, report, or inline render.
2. **Explicit inline HTML or T3 Code visual render** (when the user asks for an inline render, visual mockup, or chart, or a workflow like `side-ship` requires an inline `$show-me` preview): Design with `impeccable` (Read mode, self-contained for the `728px` T3 Code frame). For any Mermaid diagram inside that HTML, apply Mermaid v11 `look: 'handDrawn'` Excalidraw styling from [references/mermaid-handdrawn.md](references/mermaid-handdrawn.md). Verify with `html_preview`, fix any layout or contrast defects, then call `html_render` with the same source and the reported `contentHeight`. Keep the accompanying reply brief.
3. **Full HTML documents, reports, reviews, plans, dossiers, comparisons, or visual write-ups:** Publish a Postplan page via `postplan-html-default` (`editorial-html` + `html-communication`) instead of rendering inline.

## Inline chat views

Pick the smallest view that makes the point clear:

- Show workflows, lifecycles, and routing as a Mermaid `stateDiagram-v2` (default for flows):

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Draft
    Draft --> Review: open PR
    Review --> Merged: checks pass
    Review --> Draft: changes requested
    Merged --> [*]
```

- Show cross-actor interactions with `sequenceDiagram`:

```mermaid
sequenceDiagram
    participant User
    participant UI
    participant Daemon
    User->>UI: choose command
    UI->>Daemon: send expanded prompt
    Daemon-->>UI: stream result
```

- Show logic or an algorithm as pseudocode:

```text
on(save)
  if content is unchanged
    return cached result
  write new content
  return fresh result
```

- Show runtime control flow as a call tree:

```text
submitForm
  createSession
    persistPrompt
    launchAgent
  navigateToSession
```

- Show UI structure as a component tree, including state and module boundaries that matter:

```tsx
<SessionPage> (apps/example/src/routes/session.tsx)
  useSessionEvents()
  <SessionToolbar>
    <RunSkillButton> (packages/ui)
```

- Show file responsibility or a broad refactor as a shallow file tree:

```text
src/
├── commands/       # parses user actions
├── sessions/       # owns session state
└── transport/      # sends API requests
```

- Use `diff` when the point is what changes and the surrounding shape already exists. Match the diff shape to the topic.

For a component change:

```diff
 <SessionPage>
   useSessionEvents()
   <SessionToolbar>
+    <RunSkillButton />
   <SessionTimeline>
+    <SkillResultCard />
```

For a file-layout change:

```diff
 src/
 ├── commands/
+│   └── show-me.ts       # expands the slash command
 ├── sessions/
-└── transport.ts
+└── transport/
+    ├── client.ts
+    └── stream.ts
```

For a call-tree or call-stack change:

```diff
 submitForm
   createSession
     persistPrompt
+    expandSkillMention
     launchAgent
-  navigateToSession
+  navigateToSession
+    subscribeToEvents
```

For a state or control-flow change:

```diff
 on(save)
-  write content
+  if content is unchanged
+    return cached result
+  write new content
+  invalidate cache
```

- Show the whole block when most of it is new, when omitted context would hide ownership or order, or when the user needs a copyable target shape:

```ts
function expandSkill(command: string): string {
  const skillName = command.slice(1)
  return `use the ${skillName} skill`
}
```
