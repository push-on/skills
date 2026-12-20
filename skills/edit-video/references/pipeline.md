# Organize, understand, rough cut

Stages 1–3 of the pipeline. Setup is `setup.md`; the cut's technical numbers are in edit-rough-cut `references/cut-recipe.md`. Later stages are their own skills (edit-color-grade, edit-storyboard, edit-broll, edit-motion-graphics, edit-sound); review, vertical and delivery stay in this skill.

### 1.1 Analyze and organize the project folder
- List everything in the folder: videos, audio, images, project files, transcripts, logs.
- Probe each video for duration, resolution, frame rate, audio and color profile (flat/log or not).
- Map existing files in place. Use the following layout for new work. Move source files only when requested and verify relinks.
  ```
  01 Assets\01 RAW\01 A-Roll    ← people talking to camera
  01 Assets\01 RAW\02 B-Roll    ← cutaways, screen recordings, scenery
  01 Assets\01 SFX | 02 Stock | 03 Music | 04 Image And Icons
  02 Project files              ← .prproj, transcripts, scripts, working files
  03 Export                     ← finished videos only
  ```
- Decide A-roll vs B-roll by looking at a frame from each clip and checking whether there's speech.
- Report what went where in a short table.

### 1.2 Understand the video
- Transcribe everything (word-level timestamps, fillers kept).
- Read the transcripts and look at a few frames, then answer:
  - **What is it about?** One sentence (e.g. "promo for a workshop on Dec 19").
  - **What type?** Talking head, interview, tutorial, ad/promo, vlog, podcast, event, montage.
  - **Who speaks**, in what language(s), and how many takes of the same script there are.
  - **Problems:** retakes, contradictions between takes (dates, prices), on-set talk, bad audio.
- Tell the user in plain words and ask only what the footage can't answer: target length, format (16:9 / 9:16 / both), must-keep or must-cut moments, subtitles, alternate versions (e.g. two endings for before/after a deadline).
- **Study every reference the user gives** (reference videos, an animation library, the brand site and social pages, graded stills): sample frames, measure text sizes, positions, timings, music tempo/energy, cut rhythm. Write the findings in `project.md`. Later stages copy from these measurements, not from general taste.
- **Catalogue the B-roll**: who is in each clip (instructor, attendee, the host), which stretches are continuous takes (ffmpeg scene detection), where faces are, and any watermarks or on-screen text to avoid.
- **Confirm the plan before cutting.**

### 1.3 Rough cut (talking head) with video-use
Only if the footage has talking head / A-roll speech. Other types get their own branch later.
- Find the beats of the script (e.g. HOOK → MAIN POINT → DETAILS → OFFER → CTA → CLOSE).
- Pick the cleanest take of each beat from any clip. Order by script, not by clip.
- Remove false starts, restarts, stumbles, on-set talk ("cut", "what's next?"), dead air.
- Cut on word boundaries from the transcript, then snap each edge to the quietest point in the real audio.
- Render a 1080p draft.

### 1.4 Polish the cuts so they sound natural
The goal: the viewer shouldn't notice any cut.
- **Breathing space.** Don't crush pauses; people need air to follow:

  | Where | Pause to keep |
  |---|---|
  | Between words in a phrase | Leave it as spoken. Never cut here. |
  | Between sentences, same idea | ~0.25–0.4 s |
  | Change of idea / new beat | ~0.4–0.7 s |
  | After a question, punchline or key line | ~0.5–1.0 s, so it can land |
  | Before the closing line / CTA | ~0.4–0.6 s |

  Only cut a pause if that saves ≥ 0.3 s; tiny trims look like twitches.
- **Keep the breath before a sentence** if it sounds natural; cut the long dead air before it. Never cut a breath in half.
- **Audio:** one continuous track with 100 ms equal-power crossfades at every join, so the room tone never drops out. No fades to silence in the middle.
- **Picture:** at each jump cut, alternate wide / 1.2× punch-in, anchored on the eye line.
- **Check:** levels at every join (no clipped words, no dips, no clicks) and before/after frames (eyes level). Audition actual output when possible and distinguish listening checks from meter readings.

### Editing rules: how to cut

**Where to cut**
1. Cut in a pause or on a breath, never inside a word.
2. Cut at the end of a thought, not in the middle of a phrase.
3. Prefer cutting on a natural movement (head turn, gesture, blink): the motion hides the cut.
4. Keep reactions and the beat after a punchline or question. The pause is part of the line.
5. Every cut must work for picture **and** sound together.

**Types of cut, and when to use them**

| Cut | What it is | Use it when |
|---|---|---|
| **Hard cut** | Picture and sound change at the same frame | Default between clearly separate thoughts |
| **Jump cut** | Same shot, time skipped | Removing a stumble or pause in a talking head. Hide it with a punch-in. |
| **Punch-in (1.2×)** | Same shot, tighter framing after the cut | Every jump cut in a single-camera talking head; alternate wide/tight |
| **J-cut** | Next clip's sound starts before its picture | Leading into a new idea or speaker, so it feels smooth |
| **L-cut** | Current clip's sound continues over the next picture | Letting a line finish over B-roll or a reaction |
| **Cutaway / B-roll** | Cover the cut with another shot | Hiding a cut you can't hide with a punch-in, or illustrating a point |
| **Match cut** | Similar shape or motion across the cut | Transitions between scenes (montage, B-roll) |
| **Crossfade (audio)** | 50–150 ms blend of the two sounds | Every audio join in dialogue |
| **Dissolve (picture)** | Slow blend of two images | Time passing. Rarely in talking heads. |

**Never**
- Cut mid-word or mid-breath.
- Leave a fade-to-silence in the middle of speech.
- Make two jump cuts in a row with the same framing.
- Change the meaning of what someone said by joining takes.

**Output:** a rough-cut draft (`02 Project files/edit/preview.mp4`), the cut list (`edl.json`) and a decision log (`project.md`). Upload the draft for review (`review.md`), then go on to color.

### Lessons from real projects
- The first draft's cuts "sounded cut" for two reasons. ASR word times drift 50–150 ms and clip words, so snap edges to the waveform. Per-clip fades to zero make the room tone drop out, so use one continuous track with crossfades.
- Punch-ins that stack with later graphic zooms read as "too many zoom in/out". In sections with a designed camera move (an opening zoom), remove the EDL punch-ins there and let one smooth move carry it.
- When an edit point has a 1.2× → 1.0× framing change and a graphic or B-roll follows, cut the B-roll in exactly on that frame, so the zoom jump never shows.
- Keep the camera's own audio stems for each segment: the user may enhance the dialogue in another tool, and you'll need to export the raw dialogue for the exact current cut (one continuous track, same 100 ms crossfades) and re-sync their file afterwards (check the offset by cross-correlation; aim for 0 ms).
