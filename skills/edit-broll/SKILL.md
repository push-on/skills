---
name: edit-broll
description: "Stage 4 of the editing pipeline. Fills every placement cue that needs real or generated pictures (proof footage, archive, receipts and documents, montages, screen recordings, lifestyle B-roll, viewer-resonance shots, AI stills used as B-roll), with rights logged in a ledger and each clip cut to its sync word. Use for finding or choosing B-roll, \"what should cover this line\", sourcing archive or articles, screen recordings, montages, covering jump cuts or filler, B-roll that interacts with on-screen text, and checking licences before delivery. Not for: generating new stills (edit-storyboard); moving or animating clips and text over them (edit-motion-graphics)."
---

# B-roll

This stage decides which picture covers each `real` and `ai` cue in `placement.md`, and finds, cuts and logs it. Moving a still (push-in, parallax) and putting text over footage happen in edit-motion-graphics; this stage hands over the clean material and the intended move. Read [handoff.md](references/handoff.md) for the files.

## Inputs

- `placement.md`: cues with channel `real`, `ai` or build `broll`, plus `face` stretches that may need a cutaway.
- `storyboard/`: approved generated stills meant as B-roll.
- `grade/`: the LUT, so real footage sits in the video's world.

## Tools

| Job | Tool |
|---|---|
| Download a permitted clip | yt-dlp (video-use `edit/downloads/`), or the user's own media |
| Articles, documents, web pages | article-highlights skill if installed, else a clean Playwright capture or a verified screenshot |
| Screen recordings | the user's own recordings; for public demo pages a read-only browser capture |
| Cut and conform | video-use / ffmpeg: CFR working copy, trimmed range, unrelated sound removed |
| Review | Inspect selections internally. Use Review Room only for requested previews. |

Use [Astra audiovisual review](../edit-video/references/astra-review.md) to compare candidate motion to the spoken claim. Inspect entry, action, result and exit, listening for useful location sound or competing speech. Choose exact in/out points that preserve the proof. Verify the placed crop, privacy and transition on both sides. Keep private scripts and footage out of external searches.

## B-roll psychology

1. **Proof must look found, not made.** Autobiographical proof, results and claims about the real world get real material: archive, real UI, real documents, real footage, testimonials. A generated image never proves anything.
2. **Every claim gets its receipt.** Show the actual document, scan, chart or page, and mark the exact words as they are read. The highlight lands on the syllable; it is the narrator's voice made visible.
3. **Density is proof of scale.** "It's everywhere" becomes 10–15 cuts in 20 seconds, each containing the subject. You never say it; you show it.
4. **Never re-illustrate what the era illustrated.** History gets its own artifacts: engravings, cartoons, posters, ads, film reels. Cut them out and pan across them.
5. **Show them themselves.** In a long-form intro, show someone living the viewer's exact problem, with text interacting with the shot: "I know who you are."
6. **Filler lines get cheap cover, value lines get design.** Procedural steps and connective tissue are covered by screen recordings, B-roll or light text, not custom animation.
7. **Imagined things get generated pictures.** Hypothetical people, emotions, stories and history use AI stills from edit-storyboard, labelled `generated`.
8. **Name the change in understanding before searching.** For each cue, write what the viewer should understand after the shot that they didn't before. Search for that, not for the keyword.

## Method

1. **List the cues** from `placement.md` that need B-roll. For each, write: the change in understanding, the material type (receipt, archive, montage, lifestyle, screen, generated), duration (in → out) and sync word.
2. **Search specifically.** Use object + action + framing + light ("fingers typing laptop keyboard night close up"). Prefer physical details, hands, real environments and motivated light. For receipts, follow press coverage back to the primary source (paper, regulator, dataset, filing).
3. **Check rights before you cut.** Use the user's own media, licensed stock, public domain, or a permitted download. A "no copyright" title is not a licence. No bypassing paywalls, DRM or sign-ins. If there is no usable permission, use another source or an original diagram, and log the substitution.
4. **Review candidates visually** at the beginning, middle and end, then watch the chosen range. Reject staged expressions, watermarks, illegible UI, wrong devices and anything that contradicts the line.
5. **Cut to the sentence.** In on the first word of the value phrase, out when the payoff lands. Make the action readable in the first second (the payoff must be legible early). Montages: one subject per cut, cut on the beat of the speech.
6. **Conform.** Make a CFR working copy at the project frame rate, apply the project LUT (archive may keep its era look on purpose), remove unrelated audio, keep useful diegetic sound on its own stem for edit-sound.
7. **Note the move and the text** for edit-motion-graphics: push-in / pan / parallax, which words get highlighted on a receipt, and what text interacts with the shot.
8. **Write `broll/ledger.csv`** (source, rights, in/out, cue). Any `unknown` right blocks delivery. Send the selections to review.

## Which picture for which line

| The line… | Cover with |
|---|---|
| States a fact, law, quote or number of record | The receipt: document scan or page, exact words highlighted on read |
| Claims scale or ubiquity | Rapid found-footage montage |
| Names a historical era | Period artifacts: engravings, cartoons, posters, ads, archival film |
| Introduces a person | Real photo or footage (Vox: portrait cut out into a circle badge with a name label) |
| Explains a process or technology | Period diagram or educational film, annotated in motion |
| Tells the viewer's own problem | Viewer-resonance lifestyle shot, with text interacting |
| Walks through software | Screen recording: setup, action, readable result; redact identifiers |
| Describes modern digital life (Vox) | Recreated minimal UI in the motion stage, not a screenshot |
| Imagines a person, feeling or scene | Generated still from edit-storyboard, moved in motion |
| Is a story about the speaker | Their real archive; otherwise stay on the face |

## QC

- [ ] Every shot changes the viewer's understanding; none is decoration.
- [ ] Proof is real; generated pictures never stand in for evidence.
- [ ] Receipts show the exact words, with context (negations, qualifiers and denominators kept).
- [ ] The action is readable early; the cut lands on the sync word.
- [ ] No watermark, private data or wrong device; graded to the project world.
- [ ] Ledger complete; no `unknown` rights.

## References

- Vox registers (Paper World, Atlas, Field) and the 16 triggers — use the project brief
- Long-form B-roll types (viewer resonance, screen recording, filler cover) — use the project brief
- Article and document inserts: the article-highlights skill, if installed
