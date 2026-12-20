# Stills that can move: generating for HyperFrames 2D and three.js

The old pack made a finished still, then asked an AI video model to animate it. This stack has no video model. Motion is built in code, so a storyboard frame is two things at once: **the approved look** and **the parts the motion stage will move**. Plan the parts while you prompt.

## Why parts beat a finished picture

- Text baked into an image goes soft or misspelled and can't pop word by word. Every headline, label and number stays **live text** in the motion stage. In the still it is a layout mark at most.
- A flat image can only zoom. Layers can parallax, drop in, settle and be lit separately in 3D.
- A state change (card flips, box gets ticked, chart grows) is cheaper and exact as two code states than as two generated frames.

## The layer plan (write it in storyboard.md for every cue)

| Layer | What to generate | Format |
|---|---|---|
| `plate` | The ground or environment with no hero and no text: paper field, dark room, sky, desk | full frame, the video's aspect |
| `hero` | The single subject, isolated | transparent PNG, generous margin, matching light direction |
| `props` | 1–3 small elements (scraps, icons, stamps, polaroids, particles) | transparent PNGs |
| `texture` | Face art for a 3D object: card face, notebook page, poster, screen | flat, straight-on, square or the object's real ratio, no perspective |
| `comp` | The full approved composite (the look reference) | full frame; used for review and as a guide, not as the animated asset |

Not every cue needs all five. A text-only beat needs none. A Vox collage needs `plate` + `hero` + `props`. A card flip needs `texture` ×2 (front and back) plus a `comp` for the look.

## Getting clean parts out of GPT Image

- Generate the `comp` first and get it approved. Then generate the parts **from the approved comp as reference**: "Using this image, give me only the [hero] on a transparent background, same lighting and style."
- Ask for a transparent PNG. If the result fakes transparency with a checkerboard, regenerate on flat chroma green (`#00B140`) with no green in the subject, then key it in the motion stage.
- For `plate`, say what must be absent: "the same scene with no person, no text, empty centre".
- For `texture`, say "flat, straight-on, filling the frame, no perspective, no shadow, no table". three.js supplies the perspective, light and shadow.
- Keep one light direction across all parts (Vox: soft upper-left; Iman: subject lit, environment dark), so the composite holds.
- Resolution: plates at the delivery size or above (1920×1080 / 1080×1920; go 2× when the camera will push in more than about 15 %).

## State changes

Prefer code states over generated frames:
- **Card flip, notebook page, box lid, door:** one `texture` per face. The flip is real 3D in three.js.
- **Chart grows, checklist fills, counter climbs:** built as HTML/SVG in the motion stage. Storyboard only the look of the finished state.
- **Scene changes mood (warm fantasy → dark-red reality):** two `plate` versions of the same world. Iman uses this re-grade often.
- Generate an `A`/`B` pair only when the change is organic and can't be built (a person steps out of a line, a room changes), and keep everything else identical. Narrate the change ("keep everything in the scene exactly the same; now the third figure has stepped forward"). Proofread every text that was already right; edits silently rewrite it.

## Camera headroom

The motion stage pushes in, pans and parallaxes. Leave 10–15 % spare image on every side that moves, and keep the hero off the extreme edge unless it is meant to bleed off frame (Vox desk-window feel).
