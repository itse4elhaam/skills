---
name: uninterrupted-work
description: Protect the user's active session before any machine interaction, especially UI testing, T3 Code use, settings changes, installation, activation, troubleshooting or verification.
---

# Keep the user working

Assume the user is typing, dictating, presenting or using another app, even when the machine looks idle. Apply this rule to every step, including cleanup, automated jobs and delegated work. Pass it to anyone doing the work.

Before acting, consider what the user could see, hear or lose. If the action could interrupt them, choose another route. A request to test, ship, activate or prove a change gives no permission to interrupt.

- Leave focus, pointer, keystrokes, clipboard, selections, drafts, audio, recording, windows and workspaces alone. Never open visible test windows, dialogs, settings panels, notifications or permission prompts. Restoring focus afterwards still interrupts.
- Never restart, quit, force reload or relaunch a user's app or its supporting services for your work. Check launchers before invoking them. Even a help flag can raise a running app.
- For T3 Code UI work, use only the browser in the T3 sidebar. Use a dedicated tab without disturbing existing tabs. Never drive the Electron app, its menus, shortcuts or native windows. If the sidebar cannot reach a desktop-only feature, leave that check unverified. Never fall back to desktop automation.
- Prefer source, logs, read-only queries, noninteractive APIs and tests using fixtures. For other graphical apps, use headless tests with an isolated profile and no connection to the live display, clipboard or audio. Avoid operations that can launch a browser or prompt for credentials.
- If a change needs a reload, stage it safely and wait for the user's next normal launch. Preserve unsaved work and avoid writing settings that a running app could overwrite. Verify what you can independently and distinguish saved, loaded and visually verified results.

If a method fails, look for another non-disruptive method. Finish all safe work and report the specific remaining gap. Never interrupt the user just to collect evidence.
