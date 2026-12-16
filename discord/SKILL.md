---
name: discord
description: Read Discord DMs, group chats, and channels within the user's authorization. Use when asked to find, read, or summarize Discord messages.
---

# Read Discord

Follow `~/.agents/skills/uninterrupted-work/SKILL.md`. Use an authorized official Discord bot or a user-supplied export. Never drive the desktop app or use a user token, self-bot, or logged-in browser session. If neither source is available, report the access gap.

## Confirm the chat scope before reading

- A DM, group chat, or channel whose own title contains `TrueDevs` or `True Devs` anywhere (including Discord slug forms like `true-devs` or `true_devs`), regardless of case, has standing read authorization. A match in a server name alone grants no access to that server's channels. Check the specific conversation's title from metadata before fetching messages.
- For all other conversations, require the user's authorization for the exact chat. If the user explicitly asks to read an unambiguously identified chat, treat that as one-time authorization unless they explicitly grant standing access. If scope or authorization is unclear, ask which exact chat they authorize and whether access is for this request only or permanent. Default to one time.
- One-time authorization expires when the request ends. Use a standing grant only for the exact chat it covers. Honor revocation immediately, including for conversations covered by the title rule. Ask again before reading a revoked chat unless the user explicitly restores access.
- Apply these limits to exports too. Read only the messages needed for the request. Never search or fetch across unrelated chats to locate content.

## Read only

Fetch and summarize messages within the authorized scope. Never send, reply, react, edit, delete, or change Discord settings or permissions.

## Remembering decisions

Check `~/.config/work-chat/permissions.json` before each read. Use the `discord` object keyed by stable chat ID. Values are `allow` or `deny`. Denials win. Fail closed on malformed data or ambiguous identity. Preserve other entries, use private file permissions and save no messages. Write a denial for revocations. Whenever a new exact chat is authorized without a duration, ask whether to remember it and proceed for this task only unless permanent access is explicit. Never save one-time consent as a standing grant.

For a one-time grant outside the title rule, create a private file at `~/.config/work-chat/once/<channel-id>` containing the Unix expiry in seconds, at most 15 minutes ahead. Remove it immediately after the read in a finally block. Never use it for a different request or extend it beyond this task.
