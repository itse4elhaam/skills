# Raw-thoughts handoff

Turn the verbatim session log in `<bank>/sessions/` into a brief a writer, editor, or creator can work from without having been in the room.

Save the brief to `<bank>/handoffs/YYYY-MM-DD-<slug>.md` and update `<bank>/index.md` with one row per distinct take or story, setting `Status` to `handed-off` (or `raw` if the user is keeping it for themselves).

## What the brief must include

1. **Context and guardrails.** Who spoke, who the audience is, the intended funnel stage or tone, and any privacy rules such as anonymizing clients or omitting pitches.
2. **Plain-English glossary.** One-line definitions for any technical terms, references, or inside shorthand the speaker used, so a non-technical content writer never misstates them.
3. **Thought packs, grouped by theme.** For each theme covered in the session:
   - **Core stance.** One sharp sentence capturing what the speaker actually believes.
   - **Verbatim lines.** Exact spoken phrases, spicy takes, and analogies worth keeping untouched. Clean only obvious transcription typos.
   - **Story and proof.** The concrete example, numbers, or failure mode the speaker gave.
   - **Content angles.** Concrete hooks or formats for the channels the user cares about, such as LinkedIn posts, short-form video reels, or long-form arcs. Every angle must trace directly back to what the speaker said in the session. Never invent new claims or filler points.

## Coverage check

Before delivering the brief, audit it against `<bank>/sessions/YYYY-MM-DD-<slug>.md`:
- Every non-trivial story, spicy take, analogy, and example from the session appears in the brief.
- Zero previously covered rows from `<bank>/index.md` were silently recycled as new ideas.
- Voice stays true to the speaker instead of getting smoothed into generic marketing copy.

If the user asked for a shareable page such as a Postplan doc or HTML brief, build it from this saved markdown file so the bank remains the single source of truth.
