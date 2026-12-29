---
name: edit-motion-graphics
description: "Stage 5 of video editing. Build or revise motion graphics, animated UI, titles, captions, diagrams, kinetic typography, transitions and 3D scenes from the placement plan. Use for timing, easing, visual hierarchy, masks, and synchronization with narration. Includes the HyperFrames, GSAP and three.js workflow and house styles. Keep existing native projects editable. Use edit-storyboard for still assets, edit-sound for the mix and edit-video for delivery."
---

# Motion graphics, text and captions

Build what `placement.md` planned, in the look `storyboard.md` approved, with the rules below. Read [handoff.md](references/handoff.md) for the files. The full rulebook is [animation-system.md](references/animation-system.md); the project, footage, captions and renders are in [hyperframes-project.md](references/hyperframes-project.md); the 2D house recipes in [house-motion.md](references/house-motion.md) and the 3D builds in [recipes-3d.md](references/recipes-3d.md).

## Inputs

- `edl.json` (the cut) and `placement.md`: cues (in/out, type, channel, hero, sync word, build hint), style, canvas, chapter device, bookend.
- `storyboard/`: approved comps, layers, textures, intended camera moves, text to build live.
- `broll/`: clips plus their intended moves and text interactions.
- `grade/palette.json`: ground, ink, accent, texture. `grade/grade_vN.cube` for the graded proxies and finals.
- Scribe `caps.json` of the current draft for captions.

## One project, one timeline

`edit/hf/` is the whole edit, like one Premiere sequence ([hyperframes-project.md](references/hyperframes-project.md)):

| Layer | Built as |
|---|---|
| A-roll | `<video>` per EDL range in `#cam`, graded proxies or finals from `cache/` through a junction (never copied); camera moves animate `#cam` |
| B-roll and stills | timed `<video>` / `<img>` in `#broll`, read from `broll/` and `storyboard/` through junctions |
| Text, lower thirds, UI cards, icons, charts, SVG draw-ons, templates | HTML/SVG built by a cue module, GSAP tweens on the root timeline, house curves from [eases.js](assets/eases.js) |
| Captions | one layer from Scribe caps, [captions.js](assets/captions.js) (the house word reveal) |
| Anything in depth: card flips, chapter boards with a moving camera, objects arriving in space, plinths, notebooks, particles, glossy heroes, collage layers at real depths | a three.js scene registered with [three-kit.js](assets/three-kit.js), drawn into the one `#gl3d` canvas ([recipes-3d.md](references/recipes-3d.md)) |

- **Live compositing, one final render.** Layers stack in the page, so nothing is rendered per cue, nothing needs alpha (no `mov`, `webm` or `png-sequence` output), and no segments are joined. The final is one render of `index.html` with the mix on its timeline.
- **Graded proxies for preview, graded finals for the render**, made by [media.py](scripts/media.py) into a disposable `edit/cache/` and swapped with `media.py use`.
- **No CSS 3D.** `perspective`, `rotateX/Y`, `rotate3d`, `preserve-3d` and GSAP `rotationX/Y` are banned; real depth is three.js.

Use [Astra audiovisual review](../edit-video/references/astra-review.md) to locate the spoken cue, first movement, impact, readable hold and exit on the same clock. Inspect consecutive frames at collisions or fast moves. When sound is available, compare the visible action with its syllable and effect. Fix timing or occlusion in the editable layers, regenerate affected cues and retest the encoded sequence.

## Motion psychology (the short version)

1. **Motion means "this matters", but only on value sentences.** Never animate delivery; the bare face gives motion its contrast.
2. **Front-load, ease out, never freeze.** Motion starts on frame 1, the fast part is over in about a second, and a subtle drift runs to the last frame.
3. **Build from blank:** empty → object → text, word by word, all in within about 2 s. Never open on a finished frame.
4. **The visual performs the sentence.** The main entrance lands on the sync word.
5. **One new element per beat**, with entrances overlapping. Return to a graphic only to change it.
6. **Simple camera:** gentle zoom-in, slow drift, a steady push on cinematic scenes. No twists, swoops or spins.
7. **The hook is captions only.** The first animation lands on the next sentence.
8. **Restraint is premium:** one accent, small well-set type, empty space, one hero.

## Method

1. **Set up the project once** ([hyperframes-project.md](references/hyperframes-project.md#setup-once-per-video)): `setup_hf.py` (template, libraries, vendored gsap and three, `brand.css` from `palette.json`, local fonts), then `media.py proxies`, `media.py use proxies`, `media.py aroll`. Use the exact source fps for every snapshot and render. For a long-form or framework video, build the chapter device / roadmap **first**: it recurs, and its quality sets the bar.
2. **Per cue, choose the type.** Use the style's table in [animation-system.md](references/animation-system.md) §4 (Iman scene types, Vox triggers, Apple Clean arc, long-form library) and §7 for what each old pack recipe becomes; then 2D or three.js.
3. **Mock up the hard ones** as a single frame (`snapshot --at <t>`) and get approval before animating (Apple Clean and long-form always).
4. **Build each cue as a module** in `hf/cues/`, with its times and sound events in `hf/cue-times.js`. Entrance on the sync word, ease-out curve, overlap, idle drift, exit only when the cue doesn't end on a cut. Text stays live. 2D follows [house-motion.md](references/house-motion.md), 3D [recipes-3d.md](references/recipes-3d.md).
5. **Captions.** Scribe `-s caps` on the current draft, `caps_js.py`, then `Captions.build` in `main.js`: one layer, the house reveal, one accent word per line, in the safe zone and clear of the face.
6. **Check frames, then draft.** `check` (fix every error), `snapshot` at the entrance peak, the settle and the last frame of each new cue, then a draft render of the whole timeline on proxies.
7. **Export `cues.json`** with [export_cues.py](scripts/export_cues.py), for edit-sound. Never hand-write it.
8. **Review.** Inspect the delivered frame rate, title holds, motion and sound cues in context. For an authorized preview use Review Room, read pins with `get_frame`, fix the source and verify the revision before replying.
9. **Final, once.** After the mix lands: `media.py finals`, `media.py use finals`, `media.py aroll --audio mix`, render at full quality, then `media.py clean` when the export is approved.

## QC

- [ ] Each cue does one job and lands on its sync word; nothing animates over the hook.
- [ ] Motion from frame 1, ease-out entrances, never a frozen frame, camera simple.
- [ ] Built from blank; text word by word within ~2 s; letters crisp.
- [ ] The hero is the brightest element; one accent; palette from `palette.json` only.
- [ ] No CSS 3D; anything in depth is three.js with textures loaded (no blank faces) and seek-stable (`snapshot --at t,0,t` matches).
- [ ] One HyperFrames project: no per-cue renders, no ProRes or alpha files, no joined segments; `check` passes.
- [ ] Same motion language across the set; never the same type twice in a row (long-form).
- [ ] Captions in safe zones (`safe_zone_sheet.py` for 9:16), never on the face.
- [ ] `cues.json` matches the final motion clock. Only intended previews reached Review Room. Preserve linked caches and approved versions.


## Public edition

Use the project brief and your own authorized references. The external style packs and example boards are not bundled. Read [the handoff guide](references/handoff.md) for the shared files.
