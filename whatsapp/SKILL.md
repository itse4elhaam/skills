---
name: whatsapp
description: Mandatory before reading or sending anything on WhatsApp. Enforces triple confirmation before messaging others, self-chat searchability, and TrueDevs-only default read access.
---

WhatsApp is high-stakes personal and work communication. Every read and send follows one of the three branches below.

## Sending to anyone other than self-chat

Require **three separate confirmations** before sending to any chat other than Elhaam's self-chat (`(You)` / `Me (You)` with his profile picture):

1. Ask Confirmation 1/3 quoting the **exact recipient name** and **exact message text**. Stop and wait for Elhaam's explicit `yes`.
2. After `yes`, ask Confirmation 2/3 quoting the **exact recipient name** and **exact message text**. Stop and wait for Elhaam's explicit `yes`.
3. After `yes`, ask Confirmation 3/3 quoting the **exact recipient name** and **exact message text**. Stop and wait for Elhaam's explicit `yes`.
4. Send only after three distinct turns each receive an explicit `yes`.

Hard guardrails:
- Never bundle confirmations into one turn.
- Never infer consent from a single `yes`, an earlier instruction to send, or an edited draft. If the recipient or text changes, restart at 1/3.

## Sending to self-chat (`(You)` / `Me (You)`)

Send when Elhaam asks, with no triple confirmation required.

Format every message for WhatsApp search:
- Lead with concrete searchable keywords and context (topic, origin, key terms) before any URL or note.
- Example: `Daily diet plan (made in T3 Code) - 80kg recomp, 4 AM digestion: <url>`
- Never send a bare URL or context-free drop.

## Reading chats

- **TrueDevs chats and groups** have standing read permission when the displayed chat or group title contains `TrueDevs` or `True Devs` anywhere, regardless of capitalization. Apply the match to the title only.
- **All other chats** require Elhaam’s explicit read permission for the exact chat. Name the exact chat when asking and offer access for the current task or standing access. Treat an affirmative answer without a duration as permission for the current task only. Record standing permission only when Elhaam explicitly grants it for that chat.
- Elhaam can revoke permission at any time, including standing permission. Stop reading the affected chat and remove any saved grant. A revocation overrides the TrueDevs title rule for the affected chat until Elhaam explicitly restores access.
- Use chat titles only to identify and scope reads. Avoid reading message previews, notifications, or search snippets from unrelated or unauthorized chats. If a view would expose those contents, use a title-only view or ask Elhaam to identify the exact chat.

Use WhatsApp Web in a dedicated background T3 sidebar tab. Filter rows by the displayed title before extracting any content. Never dump the entire chat list. Report how much history was available.

## Remembering decisions

Check `~/.config/work-chat/permissions.json` before each read. Use the `whatsapp` object keyed by stable chat ID (or an unambiguous exact WhatsApp title when no ID is available). Values are `allow` or `deny`. Denials win. Fail closed on malformed data or ambiguous identity. Preserve other entries, use private file permissions and save no messages. Write a denial for revocations. Whenever a new exact chat is authorized without a duration, ask whether to remember it and proceed for this task only unless permanent access is explicit. Never persist one-time consent.
