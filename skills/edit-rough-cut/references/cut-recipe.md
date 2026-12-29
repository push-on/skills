> Copied from video-edit-pipeline `references/recipe.md` (the older all-in-one skill, now retired). It names tools this stack no longer uses (Higgsfield, Kling, Seedance, Nano Banana, After Effects, Premiere or Submagic). Read those parts for the intent and build with the tools in this skill's SKILL.md.

# Talking-head edit recipe

A general method for cutting talking-head A-roll: multiple takes of a script → one tight, clean edit where the cuts don't feel like cuts.

## 0. Setup
Tools, transcriber choice and keys: see `setup.md`.

## 1. Transcribe
- Use the tool picked in step 0, with **word-level timestamps** (needed for clean cuts). Keep filler words; don't let the tool tidy the text.
- Save transcripts in `02 Project files/Transcripts`. Reuse them; only re-transcribe if the video file changed.
- Pack into a phrase-level view (video-use `pack_transcripts.py`) to read all takes side by side.

## 2. Pick takes
- Identify the script's beats (e.g. HOOK → MAIN POINT → DETAILS → OFFER → CTA → CLOSE).
- For each beat, take the cleanest delivery from any clip. Order by script, not by clip.
- Drop false starts, restarts, stumbles, on-set talk ("cut", "what's next") and dead air.
- Resolve conflicting dates, offers and facts against the approved script or ask. A later take alone is inconclusive.

## 3. Cut points (audio first)
1. Start from transcript word boundaries, padded about 80 ms before and 120 ms after.
2. Find pauses with ffmpeg `silencedetect` at about **−32 dB** (check against the clip's noise floor; −38 dB can miss room-tone gaps).
3. Cut a pause inside a take only when that saves ≥ 0.3 s. Smaller jump cuts read as twitches.
4. **Snap every edge to the quietest 30 ms point within ±150 ms in the real waveform.** ASR word times drift 50–150 ms and will clip words otherwise.
5. Don't pad into a neighbouring word that was cut. ASR often stretches word ends into silence, so trust the waveform over the transcript.
6. Align every edge to the source frame grid so picture and sound lengths match exactly.

## 4. Hiding jump cuts
- **Alternate framing at every cut:** wide (1.0×) / punch-in (1.2×).
- **Anchor the zoom on the eye line** (measure eye position on a gridded frame). The eyes then keep their screen position across the cut, and headroom is kept.
- Crop math for zoom `z` around anchor `(ax, ay)`: `crop=iw/z:ih/z:x=iw*ax*(1-1/z):y=ih*ay*(1-1/z)`.
- Shoot 4K if possible: a 1.2× crop holds up for a 1080p delivery.

## 5. Audio joins
- Build the audio as **one continuous track**, never per-clip with fade-to-zero. Short fades to silence make the room tone drop out, and that dip is what makes a cut audible.
- Give each piece 50 ms handles past its cut, and overlap neighbours with a **100 ms equal-power crossfade** (`acrossfade=d=0.1:c1=qsin:c2=qsin`).
- Use short fades (3 ms) only at the very start and end.
- Loudness: two-pass loudnorm to −14 LUFS, −1 dBTP.

## 6. Picture
- Flat/log footage: look at a frame and correct by eye (contrast, saturation, gentle S-curve). Compare 3–4 strengths side by side and check skin tones.
  Example starting point: `eq=contrast=1.25:saturation=1.28,curves=master='0/0 0.06/0.02 0.25/0.20 0.75/0.82 1/1'`
- Apply only an authorized grade and only to eligible sources. The bundled renderer uses a global filter and forces BT.709 tags. Use the native picture pipeline when these defaults are incompatible.
- Preserve the actual color characteristics. Convert range only when needed for the delivery spec. Apply matching tags after a verified transform. Never relabel an incompatible camera transfer as BT.709.
- Render a 1080p draft for review; render the final at source resolution.

## 7. Checks before showing
- Audio level at each cut edge, on the source: it should be at room tone, not mid-speech.
- On the rendered output: no level dip below room tone and no sample jumps at any cut.
- Before/after frames at every cut with an eye-line guide: framing alternates and the eyes stay level.
- Match the actual duration to the EDL. Listen to decoded speech across each join and compare eye line, room tone and breath with the uncut handles. Log anything still unheard.

## Folder use
- Working files and scripts: `02 Project files` (e.g. `02 Project files/edit`). Final render: `03 Export`.
- Scripts (in the skill's `scripts/`, run with `--edit-dir "<project>/02 Project files/edit"`): `build_edl.py` (reads `plan.json` → `edl.json`), `render_edit.py` (draft, or `--final -o`), `analyze_cuts.py` (audio level at cut edges). Per project, write only `plan.json`: sources, beats, grade, eye anchor, keep_pause.

---

## Rough-cut prompt

> Use Video Use and Scribe if available. Transcribe the takes in [footage folder] with word times. Keep mixed-language phrases as spoken. Choose the cleanest take for each idea, remove retakes and false starts, and stitch the best lines into one story. Keep natural pauses. Flag conflicting dates or offers. Give me a 1080p dialogue draft before graphics.

For precise follow-ups use [prompts 04 and 05](../../edit-video/references/prompts.md) for framing and audible cuts.
