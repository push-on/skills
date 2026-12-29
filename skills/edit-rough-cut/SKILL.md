---
name: edit-rough-cut
description: "Stage 1 of the editing pipeline. Builds the story and the cut from raw footage or a transcript using editing psychology (hooks, story order by role, value vs filler, retention shape), then plans where every animation, B-roll, AI scene and caption will go as a placement cue sheet. It plans placements but builds none of them. Use for rough cuts, choosing takes, cutting shorts out of long-form, restructuring a story, \"where should animations go\", annotating a script with animation boxes, Iman-style or Vox-style planning, and density or retention questions. Hands off to edit-color-grade, edit-storyboard, edit-broll, edit-motion-graphics and edit-sound through placement.md. Not for: the whole edit end to end, review rounds or exports (edit-video); building any graphic (edit-motion-graphics)."
---

# Rough cut and placement plan

The rough cut decides what the viewer hears and in what order, and where every visual will go. Nothing gets built here. The motion stage designs the graphics, but it only builds what this stage placed.

Read [handoff.md](references/handoff.md) once per project. It defines `story.md`, `edl.json` and `placement.md`, which this stage writes.

## Tools

| Job | Tool |
|---|---|
| Transcribe | Scribe through video-use (`helpers/transcribe_scribe.py`, `-l bn` for Bangla mixed with English). Word timings, fillers kept |
| Read takes | video-use `takes_packed.md` |
| Cut | video-use EDL, or [build_edl.py](scripts/build_edl.py) → `edl.json`; cut method in [cut-recipe.md](references/cut-recipe.md); draft with [render_edit.py](scripts/render_edit.py) |
| Check cuts | [analyze_cuts.py](scripts/analyze_cuts.py) (edges landing mid-speech) |
| Preview | Keep full-edit tests private. For an intended dialogue draft, use Review Room and preserve the previous version. |

Use [Astra audiovisual review](../edit-video/references/astra-review.md) to compare delivery, breaths, look direction, gestures and screen results across takes. Use word timings for navigation. Listen across each join with handles and inspect its picture continuity. Fix clipped consonants, false starts or unexplained changes of position. Run the available cut tools, render the requested rough cut and verify the resulting EDL against it.

## Editing psychology (read before touching the transcript)

1. **Every visual does one job: value or retention.** Value makes a point land: a definition, a list, a comparison, a claim or stat, a result, a promise, a transition. Retention keeps them watching: the hook visual, the roadmap, chapter breaks, curiosity teases. If you can't name the job, it is decoration. Cut it.
2. **The hook opens a gap and says "this is for me", in the first line.** There are six hook types: blunt negative, a question they already ask, a novel claim, a story/date opener, desire with an embedded negative, and a familiar topic with a twist. A hook the clip can't pay off is the wrong hook.
3. **Order by role, not by when it was said.** Hook → contrast/stakes → mechanism or proof → escalation → turn → payoff. The last beat is always the payoff. Use the speaker's own transition phrases as seams. Bookend when you can (open and close on the same anchor).
4. **Exclusion is the craft.** Cut detail that does not move cause → effect → lesson, even good detail. Cut tangents, sponsor reads, housekeeping, inside jokes and stumbles. One idea per short; a second lesson is a second short.
5. **Motion teaches "this matters" only by contrast.** Stories, rants and nuance stay on the bare face, and the face owns about two thirds of the runtime. Never trim a story to make room for graphics.
6. **Shape the attention curve.** The intro is the densest part (2–5× the body). A roadmap or chapter device is the progress bar of a long video. Chapter breaks reset attention. The outro completes the roadmap.
7. **The hook line is captions only.** No animation competes with the first read; the first animation lands on the sentence after the hook.
8. **Feel before illustrate.** For each section, ask what the viewer feels (skeptical, curious, overwhelmed, relieved) and what would earn its place. The pain comes before the fix.
9. **Prefer the visual clip.** When two clips are equally strong, keep the one with concrete nouns (a counter, a locked door, before/after). Abstract argument is hard to show.
10. **Never invent words.** Light cleanup only (ums, stammers, false starts).

## Pick the style first

Use the brief and supplied references. Resolve routine choices independently. It sets the density and the channel mix.

| Style | Read | Density |
|---|---|---|
| Iman (talking-head education) | Use the approved project reference | intro 4–10 events in 60 s; body one every 25–35 s; 22–36 % of runtime animated; events 4–12 s |
| Vox (documentary explainer) | Use the approved project reference | every beat is a receipt or a diagram; one new element per beat |
| Long-form YouTube (8–22 min, chapters) | Use the approved project reference | ~1 visual per line for 60–90 s, then 1 per 3–4 lines |
| Short-form / white-minimal | Use the approved project reference | 45–75 s; hook captions only, then many animated beats of ~5 s |

## Method

1. **Ingest.** Find the footage, the script or transcript, client notes and references. Transcribe with word timings if there is no usable transcript yet. Reuse cached transcripts.
2. **Read everything once with no cutting.** List the topics, stories, claims and the natural threads. For long-form input that should become shorts, mark hook candidates and archetypes (documentary story, principle-lesson, psychological reframe). Keep the shorts from overlapping.
3. **Write `story.md`.** Include the chosen hook and why it works, the beats with their roles, the payoff, and what was excluded and why. For shorts, include the following (assembled transcript, hook type, flow, cut list, visual potential, source timecodes).
4. **Cut.** Take the cleanest delivery per beat, ordered by role. Cut on word boundaries, snapped to the quiet point in the waveform, with 30–200 ms padding and continuous audio with crossfades ([cut-recipe.md](references/cut-recipe.md)). Keep natural pauses. Alternate framing at jump cuts only where that hides them.
5. **Tag every line.** Give each line one of: claim · concept · number · transition · promise · proof · quote · story/nuance (face) · filler. In long-form also mark value vs filler. Numbers are always visualised.
6. **Design the spine visuals first.** Decide the chapter device / roadmap (one recurring object that marks progress, built in the intro, returned to at every chapter, completed at the end). Decide the bookend object if the promise can be an object. Decide the canvas in one line (accent colour, ground, type).
7. **Place the cues.** For each tagged line, decide:
   - **In / out:** in on the first word of the value phrase (mid-sentence is normal); out when the payoff lands; cut straight back to the face.
   - **Channel:** `full` for concepts, claims, chapters and big numbers. `ui` for definitions, lists and key phrases with the face still visible. `ai` for hypothetical people, emotions, stories and history. `real` for proof (archive, real UI, receipts; proof must look found, not made). `promo` for offers. `caption` for the hook.
   - **Hero:** the single word, number or object. If you can't name it, the cue is not a major.
   - **Sync word:** where the main entrance lands. The visual performs the sentence.
   - **Build hint and still:** see the table below.
   - Vox: one new element per beat, a register (Paper World / Atlas / Field) and one persistent set.
8. **Mark `face` rows.** Bare-face stretches are placements too: stories, rants, de-escalation after a pitch. Up to 60–100 s of face is fine on a story. Avoid going much past 2 minutes.
9. **Density check.** Count intro events, the body rhythm and the animated share of runtime against the style table. Never use the same visual type twice in a row. Cut the weakest events if over; add a `ui` or text-only beat if a value stretch is bare.
10. **Write `placement.md`** in the [handoff](references/handoff.md) format and render the dialogue draft. Send both to review. The plan gets approved before any storyboard or motion work starts.

### Build hint and still

| Cue looks like | build hint | still |
|---|---|---|
| Text pop, key phrase, list, lower third, caption | `2d` | no |
| UI cards, chart, diagram, roadmap in 2D | `2d` | only if the look needs one |
| Physical object, card flip, chapter board, plinth, notebook, anything with a moving camera in depth | `3d` | yes, one per state |
| Artistic or AI scene (person, emotion, history) | `2d` (layers + camera) or `3d` (depth planes) | yes; `x2` if something must change |
| Real footage, receipt, screen recording | `broll` | no |

## QC before handing off

- [ ] The hook opens a gap and signals relevance in the first line, and it is captions only.
- [ ] Every beat continues the hook's story; the last beat is a payoff.
- [ ] No tangents, ads or filler survive; seams are the speaker's own words.
- [ ] Cuts don't clip words (`analyze_cuts.py` clean); audio is continuous.
- [ ] Every cue has a job, a channel, a hero and a sync word; every `full` cue names its hero.
- [ ] Density matches the style; the face still owns most of the runtime.
- [ ] The chapter device / roadmap and the bookend are defined (long-form and framework videos).
- [ ] The story, EDL and placement list agree with the reviewed cut. Record remaining playback gaps and any authorized review link.


## Public edition

Use the project brief and your own authorized references. The external style packs and example boards are not bundled. Read [the handoff guide](references/handoff.md) for the shared files.
