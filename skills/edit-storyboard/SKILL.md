---
name: edit-storyboard
description: "Stage 3 of the editing pipeline. Turns every placement cue that needs a picture into approved GPT Image stills (AI scenes, B-roll stills, chapter devices, diagram scenes, Vox collages, white-minimal objects, cinematic shots), generated as separate layers and textures so the HyperFrames motion stage (2D and three.js) can move them. Use for writing or fixing image prompts, Iman-style or Vox-style designs, \"generate the stills for this plan\", storyboarding B-roll or motion graphics, building a chapter card system, character-highlight or diagram scenes, and checking generated frames for typos, counts and continuity. Makes still images only. Not for: animating them, chapter-card flips or any motion (edit-motion-graphics); sourcing real footage (edit-broll)."
---

# Storyboard with GPT Image

Use [Astra audiovisual review](../edit-video/references/astra-review.md) on the spoken line, preceding shot and next action when available. Pick the frame that best conveys the point at the stressed word. Compare at final crop for hierarchy, reading time and continuity. Fix an unclear silhouette, misleading evidence or premature reveal in the source layers before handoff.

Every cue in `placement.md` marked `still: yes` gets a visual check here, before anyone builds motion. Read [handoff.md](references/handoff.md) for the files.

## Inputs

- `placement.md`: style, canvas line, chapter device, and each cue's hero, idea, channel and build hint (`2d` / `3d`).
- `grade/palette.json` from edit-color-grade: ground, accent, texture.
- Reference images the user supplies (the strongest input; they carry the style).

## Build the frames

Use the available image generation tool for authorized assets and inspect its actual outputs. Keep prompts and references in `storyboard.md`, layers in `storyboard/<cue-id>/` and internal alternatives private. Preserve supplied designs. If generation is unavailable, prepare the affected cue and continue with existing material.

## Design psychology

1. **Describe a filmed physical thing, never a graphic.** "Realistic playing cards with a printed edge" gives cinema; "rounded rectangles with gradient fills" gives cheap flat graphics. Objects have material, weight and a room.
2. **References carry the style; the prompt carries the facts.** Don't describe a style you can attach. State subject, count, action, camera, placement and exact text.
3. **Feeling words beat parameters.** "Super premium, matte black" outperforms hex codes and pixel radii, except in Vox, where the fixed Style Prefix and accent hex are the system.
4. **One focal point, ranked light.** Rank visibility ("the rings barely visible, the hands visible, the brain very visible"). The subject of the spoken sentence must be the brightest pixel.
5. **Leave 30–60 % negative space.** Use small, well-set type, not oversized text.
6. **The colourway is the constant.** Render style may flex between scenes; palette.json may not.
7. **Absence is a design choice.** Breathers, conclusions and rants get no generation. The cue sheet already marks them `face`.

## Method

1. **Lock the canvas.** Use the colourway from palette.json and decide the recurring avatar if the video has autobiographical scenes (define it once, chain it after). Make the chapter device's master frame **first**: it sets the video's premium level and becomes the most reused reference.
2. **Pick the formula per cue** from the table below.
3. **Gather references.** Use 3–4 style references for a new world, the previous approved output for a series, and element sources for composites ("the glow from image 1, the layout from image 2").
4. **Write the prompt.** Put exact text in quotes and say "the text says…". Give counts. Use one camera sentence. Describe positions in plain corner language. Ban grain ("perfectly clean and sharp, no film grain, no noise") except in the Vox and paper worlds, where grain is the look.
5. **Generate two options**, pick one, and **lock scene 1's look**. Then roll it across the set by chaining the approved frame as the style reference ("in this exact same style").
6. **Make the parts.** From each approved comp, generate the `plate`, `hero`, `props` and `texture` layers the motion stage needs ([layered-stills.md](references/layered-stills.md)). Keep headlines and numbers out of the image; they are built live.
7. **QC every frame** against the list below. Record the chosen frame, layer plan, intended move and review state. Only mark user approval when received.

| Cue type | Formula | Read |
|---|---|---|
| Chapter device master (card board, notebook, plinth row) | New master scene with role-assigned references | Use the approved project reference |
| Chapter state (card N flipped, line N written) | Textures for three.js, or a state edit on the wide master | Use the approved project reference |
| Artistic AI scene (people, emotion, story) | "In this exact art style" + count + action + one camera sentence | Use the approved project reference |
| Character highlight | Crowd darkened or desaturated-faceless, subject in accent outline | Use the approved project reference |
| Diagram scene (abstract idea) | Attention language: focus vs blur, centre vs edge, glow vs dark | Use the approved project reference |
| Scene + caption split | Scene on one side, small sans caption space on the other | Use the approved project reference |
| Vox collage, chart, evidence | Style Prefix + 1 of 10 archetypes + variables + Negative Guard | Use the approved project reference |
| White-minimal object scene | Off-white or B&W world, one glossy hero, space for a headline | [white-minimal look](references/styles/white-minimal/look.md) |
| Cinematic story shot | Style prefix + blocking + acting beat + lens + light | [shot design](references/film-grammar/shot-design.md) |
| Real proof, archive, receipts | Not generated: send to edit-broll | [edit-broll](../edit-broll/SKILL.md) |

## QC per frame

- [ ] Every word is exactly right (check against the plan); no typos and no mixed spellings.
- [ ] Counts are correct (5 cards, 4 people…).
- [ ] Continuity with sibling frames: style, cast, wardrobe, layout of persistent worlds. Previously revealed text is unchanged.
- [ ] The brightest element is the sentence's subject; one accent, used for meaning.
- [ ] No uninvited style drift; grain only where the world wants it.
- [ ] Room for the planned camera move and for live text; parts generated for everything that will move.

## Hands off to

- **edit-broll:** generated stills used as B-roll (`ai` channel), with `rights: generated`.
- **edit-motion-graphics:** `storyboard.md` with approved comps, layer files, textures, intended camera moves and text to build live.


## Public edition

Use the project brief and your own authorized references. The external style packs and example boards are not bundled. Read [the handoff guide](references/handoff.md) for the shared files.
