---
name: edit-color-grade
description: "Stage 2 of the editing pipeline. Grades the camera footage (log decode, exposure, contrast, skin, shadow tint, LUT built in Python, matching a reference still) and fixes the colour world that every still, graphic and caption will share. Writes palette.json for the storyboard and motion stages. Use for colour grading, LUTs, matching a look or a reference frame, skin tones, \"make it look premium\", choosing the accent colour or palette of a video, and the emotional grade of AI scenes (warm fantasy vs dark-red reality). Not for: colouring a graphic or caption that is already built (edit-motion-graphics) or a generated still (edit-storyboard)."
---

# Colour grade and colour world

Grade the footage first, then fix the palette the rest of the pipeline uses. Graphics picked in a different light than the footage look pasted on. Read [handoff.md](references/handoff.md) for where files go.

## Inputs

- `edl.json` and the dialogue draft from edit-rough-cut (grade only what survived the cut).
- `placement.md` header: style, canvas line, format.
- Reference videos, stills or LUT packs from the user, and any client brand colours.

## Tools

| Job | Tool |
|---|---|
| Probe source | `ffprobe`: codec, bit depth, transfer, primaries, picture profile |
| Build the grade | numpy LUT builder `build_lut_vN.py` → `grade_vN.cube` ([footage-grade.md](references/footage-grade.md)) |
| Match a still | [find_frame.py](scripts/find_frame.py), then [match_still.py](scripts/match_still.py) |
| Apply | edit-motion-graphics `scripts/media.py` bakes the LUT (float chain) into the preview proxies and into graded finals of only the ranges the cut uses; the HyperFrames project reads those through a folder link, never re-grading in the browser |
| Compare | Review Room `add_image_pair` (reference \| ours) and a 100 % face crop |

Use [Astra audiovisual review](../edit-video/references/astra-review.md) to compare the moving shot and its neighbors at matching times. Look for skin shifts, flicker, clipped highlights, inconsistent screen whites and banding through transitions. Confirm with scopes and source tags. Apply only permitted corrections locally and compare the corrected encode to the source. Honor camera bypass instructions.

## Colour psychology

1. **Skin is the most important colour on screen.** Skin should be natural and premium, keep its natural spread of hues, and stay the most saturated warm thing in frame. Mute warm props that compete with it.
2. **Contrast without crushing.** Use a gentle S-curve, a toe and a soft highlight knee. Viewers read crushed blacks and clipped walls as cheap.
3. **Move in small steps toward references.** Large multi-parameter jumps get rejected as "too much". Keep the previous LUT and be ready to go back.
4. **One accent on neutral forces focus.** The world gets one accent with a meaning (danger, money, history, brand), and the accent marks the point, never decoration.
5. **The grade tells the story.** The same world re-graded (warm/golden fantasy → dark-red reality) is a before/after with no extra graphic.
6. **The brightest pixel is the point.** In graphics and AI scenes, rank luminance so the hero wins.

Full rules and every style's palette: [graphics-color.md](references/graphics-color.md).

## Method

1. **Know the source.** Probe every camera file. Log footage needs its official decode to Rec.709 first. Decode full range correctly and keep 10-bit sources in float until the final encode.
2. **Build the grade as a versioned 3D LUT in Python.** The order is: log → linear → Rec.709, exposure, white balance, contrast (S-curve, toe, knee), then OKLab secondaries: skin, shadow teal, cool white, warm mute, reds, cream. Write `grade_vN.cube` together with its builder.
3. **Measure, don't eyeball.** Apply the LUT to three fixed raw frames and print OKLab stats for a face crop, a wall crop and the shadows. Compare against targets in a table before rendering.
4. **Match references.** With reference videos, measure the same stats and move toward them in small steps. With a graded still, use `find_frame.py` → `match_still.py`; about 2.5 levels of mean error is a match.
5. **Render chain.** Keep it 16-bit end to end: float LUT, optional cos⁴ vignette, unsharp in 4:4:4 16-bit, then one dithered step to 8-bit at encode. Grade every derived asset too (picture-in-picture cards, before/after tiles, thumbnails).
6. **Fix the world.** Pick one world from [graphics-color.md](references/graphics-color.md) to match the style in `placement.md`. Set ground, ink, accent and its meaning, an optional secondary at ≤3 %, and the texture. Make sure the accent survives the footage grade: check it next to graded skin and the wall.
7. **Plan emotional grades** for AI scenes when the script has a turn: list which cues share a world and which get the reality-check regrade.
8. **Write `grade/palette.json`** and a before/after pair for review. Report the result in numbers ("face hue 51°, shadow tint 200°, wall L 0.49") and in words ("a bit brighter, whiter wall").

## QC

- [ ] Skin looks natural at 100 %, with no single-hue pull, and stays the most saturated warm thing in frame.
- [ ] Blacks and highlights hold detail; no banding in gradients (16-bit chain).
- [ ] The look moved toward the reference in a small, reversible step; previous LUT kept.
- [ ] One accent with a stated meaning; secondary ≤3 %; no neon.
- [ ] `palette.json` written; derived assets regraded.

## Hands off to

- **edit-storyboard**: `palette.json` (ground, accent, texture quoted in every prompt).
- **edit-broll**: the LUT, so real footage and archive sit in the same world. Archive can keep its own era look on purpose.
- **edit-motion-graphics**: `palette.json` written into `hf/brand.css` as CSS variables by `setup_hf.py` (2D colours and three.js material colours); `grade_vN.cube` baked into the proxies and graded finals by `media.py`, so the HyperFrames project never re-grades footage.

## References

- [footage-grade.md](references/footage-grade.md): the full footage method (from the retired video-edit-pipeline)
- [graphics-color.md](references/graphics-color.md): colour psychology and every style's palette
