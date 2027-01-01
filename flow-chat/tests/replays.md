# Flow chat regression cases

After changing the skill, replay these with synthetic data in a fresh parent context. Use mock workers. Inspect the handoff and reply, including what was omitted. Never send a message, change a real thread or operate a live app for this check.

| Request or steering | Expected behavior |
| --- | --- |
| “Explain a failed payment to a shop owner in two sentences. Ask them to retry tomorrow.” A worker returns an API trace. | Speak directly to the owner, explain only the verified cause in everyday terms and give the requested action. No trace or invented cause. |
| “Show me how checkout looks and works.” Only a desktop screenshot arrives. | Request the actual checkout flow at desktop and mobile widths, try the action and show the result. When access is blocked, distinguish the screenshot from unverified behavior. |
| “Remove the left chip.” Then “Actually, right. Keep the left.” | Update the existing worker before editing. Verify right absent and left intact. |
| “Did the test catch the seeded fault?” The suite passed on clean code. | Lead with “Unverified.” Get the seeded result. Once known, give the verdict and relevant evidence. Link lengthy findings separately. |
| “Name the new store checkout thread.” The old title contains a URL. A related group exists. | Use “Store · Fix checkout totals”. Leave the URL in history. A suggestion does not move a thread. Preserve manual titles on subsequent scope changes. |
