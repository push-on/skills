# The animation system: every motion rule in the pack, in one place

Use this for any motion design question. The style files in `styles/` hold the full evidence; this page is the working summary. Project and builds: [hyperframes-project.md](hyperframes-project.md), [house-motion.md](house-motion.md) (2D recipes and captions), [recipes-3d.md](recipes-3d.md); what each old pack recipe becomes is in §7.

## 1. Why motion works (psychology)

- **Motion means "this matters".** It only works because most of the video is a still face. Animate value sentences, never delivery.
- **One job per animation:** value (make a point land and stick) or retention (keep watching). Neither means cut it.
- **The visual performs the sentence.** The line draws its cliff *on* "falls off a cliff", and the highlighter sweeps *while* the clause is read. Sync is the product.
- **Build from blank.** A scene that opens fully formed reads as a cut to a still. Empty → object → text is what makes it feel animated.
- **One new element per beat.** Complex frames accumulate one entrance at a time, with overlapping entrances. Never cut to a finished graphic.
- **Evolution, not replacement.** Returning to a graphic must show a change (a card flipped, a territory gained, a sliver removed). That change is the visible progress of the story.
- **Repetition builds memory.** Re-use the roadmap, the chapter device and earlier scenes for recaps. The same grammar means zero re-learning; a new canvas per video provides the novelty.
- **Curiosity holds.** Face-down cards, scribbled lines, mosaic or blur over a result, a timer: each shows there is more to come without giving it away.
- **Restraint reads premium.** A simple camera, one accent, small well-set type and empty space read as expensive. Twists, swoops and stacked effects read as trying too hard.

## 2. The four laws of motion (every style)

1. **Front-load.** Motion starts on frame 1; no dead opening. Every entrance is fast then slow (ease-out). The fast part is over in about the first second.
2. **Blank → object → text.** The hero arrives with a gentle scale-and-settle, then the text pops word by word (each whole word, soft blur), the whole line in within about 2 seconds.
3. **Never static.** A continuous, very subtle drift runs to the last frame: a slow push, gentle float, boiling-line jitter, grain flicker or wind on paper.
4. **Simple camera.** A quick gentle zoom-in, then a slow drift. A steady dynamic push-in is fine on cinematic scenes. No twists, swoops, spins or orbits (the notebook's small orbit around a point of interest is the one deliberate exception). An object turns very slowly if at all.

Curve is not tempo: each move can have a sharp ease-out while the overall feel stays slow and cinematic. Treat the curve and the tempo as two separate settings.

## 3. Timing reference

| Thing | Value |
|---|---|
| Scene bed (short-form) | ~5 s |
| Event length (long-form, Iman) | 4–12 s; modern style favours 8–12 s chained mini-scenes linked by camera moves in one world |
| Text pop | all words in within ~2 s, each word ~0.7 s rise + fade + blur, starting at onset − 0.08 s |
| Stagger | words 0.03–0.08 s; list items 0.08 s; diagram satellites 1 s apart |
| Camera move with a state change | ~2 s, landing with the flip |
| Chip / label | pop to ~110 % and settle, landing on its word |
| Density | see edit-rough-cut (set there, not here) |
| Hook | captions only; first animation on the next sentence |

## 4. Style by style

### Iman (dark cinematic, five channels)
- **Full-screen majors:** one hero word, number or object, compressing the sentence to 1–3 words plus a literal metaphor object. Write-on motion, camera moves link beats inside one world.
- **On-screen UI with the face:** bottom-of-screen text in clean white with a glowing yellow underline. Rounded UI cards with subtle gradients and a glow on the key icon. Side-by-side (speaker on one side, object or text on the other). Lower thirds with icon + title + one line. Numbered items stack and persist as visible progress.
- **Full-screen UI scene types:** text-focused (one phrase centred, one word thicker or underlined with a glowing stroke); two objects (comparison, before/after, two UI boxes or icons); one object + text; three objects (chapters, numbered rounded cards); complex designs (pie of an audience with a slice selected, radial five-point UI, a sea of icons resolving to one).
- **AI scenes:** single character lit in a dark environment with thin icons and dotted lines; character in environment + thin modern text and dotted arrows; mysterious red-and-black metaphor scenes. Animate as depth planes with a slow push.
- **The five animation species** (from the winning prompts): build-on reveal, chapter transition (flip + camera move), living painting, diagram/CGI reveal, notebook device. Builds in §7 and [recipes-3d.md](recipes-3d.
- **Universal laws:** each move front-loaded, global feel slow; perpetual motion; feeling over parameters; hero gets the motion focus (unique direction, eyeline); in a split composition the camera drifts toward the caption side; captions in an illustrated world pop in the same illustrated register; SFX only, no music inside the scene.
- **Chapter device:** one recurring physical object (card board, notebook, compass, radial clock, chess pieces, plinth). Introduce it in the intro, return at every chapter with a fresh camera journey, complete it at the end.

### Vox (paper world)
- Draw-on, never fade-in: lines trace, fills sweep, outlines follow the pen; paper slides in; cutouts are *placed* with a settle.
- Pop-with-settle for chips and labels, each on its word. Sequential accumulation with overlapping entrances.
- The camera is the narrator's body: push in = look closer, pull out = context, pan = meanwhile, slide along the timeline = later. One move per beat.
- Nothing frozen: boiling-line jitter, grain flicker, slow drift.
- Emphasis is subtraction: dim everything else, or zoom into the artifact.
- Paper physics: scraps land with a slight rotation and shadow bounce, polaroids swing on pins, string tightens.

### White minimal (short-form)
- Blank → object → text on every scene; hook captions only; ~5 s beds; plenty of animated beats with text-only scenes between object scenes; vary layout and scene family each time.
- Headline small, bold, charcoal-grey; one serif accent word with a soft glow.
- Light, low, soft sound; no music inside scenes.

### Short-form Apple Clean (component system)
- 5-beat arc: hook/pain (badge + mixed headline + three pain cards), problem, reframe (vertical slider of three concepts), market/stakes (crowd visualisation), money line + CTA. Use 2–3 beats for clips under 30 s.
- Centre-cluster layout: top and bottom ~30 % empty; in 9:16 never three items side by side; mixed headline (regular connective words + bold accent key term).
- Mockup in HTML/SVG first, approved, then the same HTML as a cue module. Hard cuts; the pack's `spring()` 220/18 is `back.out(1.4)` in GSAP or `K.spring()` in 3D; repeated layouts become a function with parameters, called once per cue.

### Long-form YouTube (Ultimate Editors library)
Choose by the count of things and the job:

| Moment | Type |
|---|---|
| Line 1 | Hook visual (match cut or UI animation, numbers baked in) |
| Paying off the title | Topic confirmation text |
| The viewer's problem | Viewer-resonance B-roll with interacting text |
| Name / track record | Credibility lower third |
| What the video covers | Value stack (3 icon + text pieces) |
| Structure of the video | Roadmap (built once, returned to, crossed off) + full-screen chapter reveal with no speaking |
| Needs speaker + visual | Speaker side-by-side |
| 2 things | 2-piece animation |
| 3 things | 3-piece listicle (spread the pieces so the scene breathes) |
| 1 tool / method / page | One-object reveal |
| Minor but real point | On-screen text filler |
| Screen recording | Graphic highlight: box, pointer, glow on the click |
| Show the plan | Script on screen with the section highlighted |
| Teach a build | Reveal the destination first |
| Hold to the end | Mosaic/blur tease, timer or progress bar |
| Transition with energy | Match-cut sequence with rising SFX |
| Good vs bad | Before/after snap |
| Recall | Recap with re-used scenes |
| Offer | CTA treatment: write-on text, underlined key phrases, re-used animations |

Never the same type twice in a row.

## 5. Text and captions

- Word by word, from Scribe word onsets; each word rises, fades and un-blurs; one accent word per line.
- In a stylised world the text pops in that world's register (choppy and illustrated in a cartoon scene; clean and crisp in CGI).
- Keep text live as HTML/SVG in the page, never baked into a generated image (GPT Image also renders Bangla text unreliably).
- House caption system and its exact curves: [captions.js](../assets/captions.js) ([how to use it](hyperframes-project.md#captions)), [eases.js](../assets/eases.js); type and placement rules in [house-motion.md](house-motion.md#captions-word-by-word).

## 6. QC (look at frames, not just the timeline)

- Entrance peak, settle and last frame for every cue: motion from frame 1, a settle, never frozen.
- The hero is the brightest element; one accent; letters crisp.
- Each entrance lands on its sync word (check against Scribe onsets).
- No CSS 3D anywhere; anything with depth is three.js in the same page.
- Consistent motion language across the set (same camera grammar, same curves).
- Captions sit in safe zones (`safe_zone_sheet.py` for 9:16) and never cover the face.

## 7. Old recipe → build now

The pack built motion by prompting Kling or Seedance on a still, or in Remotion. Here is what each becomes in the one HyperFrames page.

| Pack recipe | Build now |
|---|---|
| Blank → object pops in → text pops in (Kling build-on on a textless bed, text added after) | three.js hero object: scale 0.9→1, opacity 0→1 and a small settle, ease-out in the first ~1 s, then slow drift; text as a 2D word-by-word pop in `#g2d-top`, landing right after the object ([recipes-3d §1](recipes-3d.md#1-hero-object-blank--object--text)) |
| Single still + gentle zoom (fast fallback) | `plate` scale 1→1.04 over the cue with `sine.inOut`, hero layer drifting slightly faster for 2D parallax |
| Seedance camera + atmosphere on a finished still (push-in, rain, typing, screen flicker) | push-in on the layers, plus overlay layers (rain plate, flicker on the screen layer's opacity); foley goes to edit-sound |
| Seedance state change (start + end frame) | two code states: two textures tweened (card flip, page), an SVG or HTML element changing (checklist ticks top to bottom, chart growing), or two `plate` versions crossfaded behind a motivated wipe |
| Iman build-on reveal of a master frame (empty stage, chronological arrivals, pop + fade + blur per element, overlaps) | GSAP: each element `{y: '+0.4em', autoAlpha: 0, filter: 'blur(8px)'}` → settled, entrances overlapping by position offsets, ease-out per move, slow push under everything. Board in depth → three.js |
| Iman chapter transition (card flips while the camera pans to it, 2 s) | three.js card board: flip and camera move from one time function, camera ends with the card centred ([recipes-3d §2](recipes-3d.md#2-chapter-board-card-flips-while-the-camera-pans)) |
| Iman chapter traversal (shot N starts on shot N-1's last frame) | the same scene with one time window per chapter, so continuity is automatic and earlier cards stay flipped |
| Iman living painting (characters act, choppy cartoon cadence, slow zoom) | three.js depth planes or 2D parallax from the storyboard layers, slow push, idle motion on twos. Full character acting can't come from one still: cut between 2–3 storyboard states or hold the moment ([recipes-3d §4](recipes-3d.md#4-depth-planes-collage-parallax-and-the-living-painting)) |
| Iman diagram / CGI reveal (hero first with particles, staggered entrances one second apart, diagonal corners, idle settle) | three.js: hero scales from zero inside a seeded particle burst, elements 1 s apart top-right → bottom-left → bottom-right → top-left, slow idle after ([recipes-3d §3](recipes-3d.md#3-diagram--cgi-reveal)) |
| Iman notebook device (page opens, scribble writes out, POI orbit, 45° tracking, low → top-down crane, wind) | three.js notebook: page plane with a reveal shader between scribbled and written textures, a different camera journey per chapter, vertex wind ([recipes-3d §5](recipes-3d.md#5-notebook-chapter-device)) |
| Vox 5-layer collage with parallax push-in | three.js planes at increasing depth with a perspective camera pushing in; flat version: 2D layers moving at different rates |
| Vox chart draws itself, dots pop, boiling jitter | SVG in `#g2d`: axes and line `stroke-dashoffset`, dots pop to ~110 % and settle, jitter by stepping an `feTurbulence` seed every 2–3 frames with `tl.set` |
| Vox giant hand places an object | hand cutout slides in, object drops with a small 2D rotation and a shadow bounce, settles |
| White-minimal glossy object, slow subtle turn | three.js `MeshPhysicalMaterial` with clearcoat, studio light, rotation ≤ 10° over the cue |
| Remotion `spring()` / Zod props / `V[N]-` compositions | `back.out(1.4)` or `K.spring()`; a cue module with parameters in `cue-times.js`; cue ids `C07` from placement.md |
| After Effects text pop / range selector | the house per-word reveal in [captions.js](../assets/captions.js) (rise + fade + blur, onset − 0.08 s) |
| Submagic / Opus captions | Scribe `-s caps` + `caps_js.py` + the caption layer |
| Higgsfield / Seedance native audio | edit-sound, spotted on `cues.json` |
