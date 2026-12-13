---
name: show-me
description: Use when the user asks for a quick explanation or small diagram inline in T3 Code. For full HTML reports, plans, reviews, dossiers, comparisons, or visual write-ups, route to Postplan via postplan-html-default.
---

Honor the user's requested format. For full HTML documents, reports, plans, reviews, dossiers, comparisons, or visual write-ups, publish a Postplan page via `postplan-html-default` (`editorial-html` + `html-communication`) instead of rendering inline. Otherwise, for a quick explanation or small diagram in T3 Code, explain the topic in self-contained inline HTML and show it in the thread.

Before writing inline HTML, use the `impeccable` skill for visual design and layout (Read mode for explainers and briefs, kept self-contained for the `728px` T3 Code thread frame).

Verify the page with `html_preview`, fix any layout or contrast defects, then call `html_render` with the same source and the reported `contentHeight`. Keep the accompanying reply brief.

## Compact fallbacks

If inline HTML rendering is unavailable, use a text-based view that answers the question.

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

- Show component interaction, control flow, or data flow with Mermaid:

```mermaid
sequenceDiagram
    participant User
    participant UI
    participant Daemon
    User->>UI: choose command
    UI->>Daemon: send expanded prompt
    Daemon-->>UI: stream result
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
