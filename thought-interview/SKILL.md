---
name: thought-interview
description: Run a one-question-at-a-time thinking interview to draw out authentic opinions, stories, and spicy takes for content. Use when a user wants to be interviewed, grilled for raw thoughts, or brainstorm authentic material for LinkedIn, reels, or a content team.
---

# Thought interview

Interview the user one question at a time to make them think. The goal is raw, authentic thinking: real stories, hard-won standards, clear analogies, and spicy takes. Content is a byproduct of sharp thinking, never the thing you rush toward.

## 1. Load the bank and ground yourself

1. Run `thought-bank` first. Locate or initialize persistent storage and read `index.md` so you never ask about already-covered angles.
2. Quietly read what you already know about the user from the workspace: recent projects, websites, docs, or notes. Look up facts yourself instead of asking the user to brief you on public context.
3. If the user did not pick a focus, choose 2 to 4 concrete themes grounded in their real work and absent from `index.md`.
4. Open by stating the starting theme in one line and asking **Question 1** immediately.

## 2. Interview loop, one question at a time

Ask **one question per turn**. Keep every question short enough to read in 5 seconds and open enough to talk on for 2 minutes. Write for someone who may be speaking aloud via voice dictation.

Format each turn like this:
1. **Log first.** Append the user's latest answer verbatim to `<bank>/sessions/YYYY-MM-DD-<slug>.md` before replying.
2. **Name the spark.** In one plain sentence, point to the sharpest line, tension, or analogy they just said. Skip flattery and chatbot praise.
3. **Pull the thread.** Ask the next question on the same theme to push one level deeper:
   - *Vague or safe claim* -> ask for the exact story, mistake, or scar that proved it.
   - *Polite consensus* -> ask what they genuinely believe that most peers get wrong.
   - *Jargon or insider talk* -> ask for a plain-English analogy a smart non-technical buyer would grasp in 10 seconds.
   - *Strong analogy or opinion* -> push the flip side, failure mode, or edge case where it breaks.
4. **Verify facts quietly.** When the user cites external events, stats, or names, check them in the background. Confirm or correct in one line on the next turn without breaking their flow.

Label each question with its theme and number so the user always knows where they are, for example: `Theme 1 of 3 (Developer traps) | Q2`.

Stay on a theme until it has real depth: a lived story, a clear stance, a concrete mechanism or analogy, and an edge case or pushback. Only then move to the next theme.

## 3. Check depth before closing

Keep going until the user calls time or every planned theme has genuine depth.

Before wrapping up, give an honest status check:
- Name which themes are rich enough to stand on their own.
- Call out any theme that still feels thin and offer at most one optional follow-up question to round it out.

Do not end early just to start formatting content.

## 4. Hand off raw thoughts

Only after the user confirms the interview is done, read [`HANDOFF.md`](HANDOFF.md) and package the session into a content-team brief in `<bank>/handoffs/`, then update `<bank>/index.md`.
