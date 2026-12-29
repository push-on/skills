# One HyperFrames project: the whole edit

All motion lives in **one HyperFrames project**, `edit/hf/`, the way a Premiere sequence holds an edit. Footage, B-roll, 2D graphics, text, captions and real 3D (three.js) are layers of one HTML page on one paused GSAP timeline. Nothing is rendered in pieces:

- **No per-cue renders and no transparent intermediates.** Never render `--format mov` (ProRes 4444), `webm` with alpha or `png-sequence` for this workflow. Layers composite live in the page, so a 3D card board is just the `#gl3d` canvas above the footage.
- **No chapter or segment renders joined together.** The final is one render of `index.html`, start to end.
- **Media is referenced, never copied.** Footage comes through folder links (junctions) into a disposable cache; the project folder is code and stays small.
- **Proxies for preview, graded finals for the render**, with the same file names, swapped by one command.
- **One engine.** No Remotion and no React Three Fiber in these stage skills; real 3D is three.js inside the page.

This layout was smoke-tested end to end with HyperFrames 0.9.19 (footage from two EDL ranges, a three.js card flip textured from `storyboard/`, a 2D label, captions; check, snapshot, frame-accurate render). Real projects will still teach things: fix this file when they do.

## The 3D rule

**Depth is real or it is not there.** No CSS 3D:
- banned: `perspective`, `rotateX`, `rotateY`, `rotate3d`, `transform-style: preserve-3d`, GSAP `rotationX` / `rotationY`, skew tricks that fake a tilted plane;
- allowed in 2D: translate, scale, 2D rotation (around the screen axis), opacity, blur, masks, SVG draw-ons.

Anything that turns in depth, has a camera moving around it, or sits on a surface in perspective is a three.js scene in the same page ([recipes-3d.md](recipes-3d.md)).

## Project layout

```
02 Project files/edit/
  edl.json                 the cut (video-use), read by media.py
  placement.md             the cue plan
  cues.json                exported from hf/cue-times.js for edit-sound (never hand-written)
  cache/                   disposable: proxies/r000.mp4 ..., finals/r000.mp4 ..., media.json
  hf/
    index.html             the stage: #cam (A-roll), #broll, #g2d, #gl3d, #g2d-top, #captions
    main.js                the root timeline; imports and runs every cue
    cue-times.js           the cue list (window.CUE_TIMES): the page builds from it, export_cues.py reads it
    caps.js                Scribe caps of the current draft (caps_js.py)
    brand.css              palette.json as CSS variables, @font-face for local fonts
    cues/C07.js            one module per cue: export default (tl, cue, K) => { ... }
    assets/
      footage/ -> cache/proxies or cache/finals     (junction, switched by `media.py use`)
      storyboard/ broll/ mix/ captions/ grade/ -> edit/<same>   (junctions)
      lib/       eases.js captions.js textbreak.js three-kit.js (from this skill)
      vendor/    gsap.min.js CustomEase.min.js three/ (local, never fetched at render)
      fonts/
```

## Setup (once per video)

```powershell
$S = "<skill>/scripts"
python $S/setup_hf.py edit --fonts "<font folder>"     # hyperframes init (pinned), template, libs, vendored gsap + three, brand.css
python $S/media.py proxies edit                         # graded 960 px proxies per EDL range (LUT = newest grade_vN.cube)
python $S/media.py use edit proxies                     # hf/assets/footage -> cache/proxies, plus the other junctions
python $S/media.py aroll edit                           # writes the A-roll <video> clips into #cam, CUTS and EDIT_END
```

- The page runs at the **exact source frame rate**: pass `--fps 24000/1001` (or whatever `cache/media.json` says) to every `snapshot` and `render`.
- `media.py aroll` stretches every element marked `data-edit-span` to the cut's length and writes `window.CUTS` (output times of the cuts, used by captions) and `window.EDIT_END`.
- After a recut: `media.py proxies` (only changed ranges rebuild), `media.py aroll`, re-run Scribe on the new draft for captions, and move cue times in `cue-times.js`. After a regrade: `media.py proxies` again.
- `media.py use` refuses a set that was cut for an older EDL, so proxies and finals can never drift a frame apart.

## The stage

| Layer (z order) | Holds | Rules |
|---|---|---|
| `#cam` | A-roll `<video>` clips from `media.py aroll` | untimed wrapper; camera moves (push-in, crash zoom, card shrink) animate `#cam`, never the videos. A timed wrapper around a timed `<video>` breaks frame extraction (`video_nested_in_timed_element`) |
| `#broll` | B-roll `<video class="clip" src="assets/broll/..." data-start data-duration data-media-start muted>` and stills | untimed wrapper, each clip timed itself; moves on the clip or an inner div |
| `#g2d` | 2D cues under 3D: cards, charts, SVG draw-ons, lower thirds | DOM + SVG built by the cue module, animated on the root timeline |
| `#gl3d` | every 3D cue ([three-kit.js](../assets/three-kit.js)) | one canvas, one WebGL context for the whole edit |
| `#g2d-top` | 2D text over a 3D scene | same as `#g2d` |
| `#captions` | the caption layer ([captions.js](../assets/captions.js)) | one per edit; never two caption layers |

## A cue

Every row of `placement.md` that gets motion becomes one entry in `cue-times.js` and one module in `cues/`:

```js
// cue-times.js (body is plain JSON: export_cues.py parses it)
window.CUE_TIMES = { "cues": [
  {"id": "C07", "start": 41.208, "dur": 5.5, "events": [
    {"at": 0.0, "event": "panel slides in", "kind": "whoosh", "hint": "soft air"},
    {"at": 0.62, "event": "number lands", "kind": "pop", "hint": ""}]}
]};
```

```js
// cues/C07.js: a 2D cue. Build the DOM, then place tweens at cue.start + offsets.
export default function C07(tl, cue) {
  const el = document.createElement('div');
  el.className = 'card';
  el.innerHTML = '<span class="k">Revenue</span><b>12,480</b>';
  document.querySelector('#g2d').appendChild(el);
  const n = { v: 0 }, b = el.querySelector('b');
  tl.fromTo(el, { autoAlpha: 0, y: 40, filter: 'blur(8px)' },
    { autoAlpha: 1, y: 0, filter: 'blur(0px)', duration: 0.7, ease: 'nmSoftOut' }, cue.start);
  tl.to(n, { v: 12480, duration: 1.2, ease: 'expo.out',
    onUpdate: () => (b.textContent = Math.round(n.v).toLocaleString('en-US')) }, cue.start + 0.2);
  tl.to(el, { y: -12, duration: cue.dur - 0.7, ease: 'sine.inOut' }, cue.start + 0.7);   // idle drift, never frozen
  tl.set(el, { autoAlpha: 0 }, cue.start + cue.dur);                                   // ends on a cut: no exit move
}
```

Then in `main.js`: `import C07 from './cues/C07.js';` at the top and `C07(tl, cue.C07, K);` in the cue list. 3D cues use the same shape with `K.scene(...)` ([recipes-3d.md](recipes-3d.md)).

Rules that keep every frame right:
- **Everything on the root timeline.** One `gsap.timeline({paused: true})` registered as `window.__timelines.main` in `main.js`. Cue tweens are placed on it at absolute times; never make a second paused timeline (a paused child does not advance when the root is seeked).
- **Visibility by GSAP**: `autoAlpha` sets and tweens. Elements created in JS never get `data-start`.
- **Deterministic**: no `Date.now()`, no timers, no `Math.random()` (use `K.rand(key)`), no network at render. Every asset is a local file.
- **Assets hold the render**: textures, models and fonts go through `K.ready()` / `K.tex()` / `K.glb()`, which feed `window.__hf.buildReady`.
- **House curves** from [eases.js](../assets/eases.js): `expo.out` entrances and pops, `nmSoftOut` card and label slide-ins, `expo.in` exits, `expo.inOut` A→B moves, `nmMoveSoft` gentle repositions and camera moves, `sine.inOut` drifts and fades. A bouncy settle is `back.out(1.4)`.
- **Text stays live**: HTML/SVG text, never baked into a generated image. Bangla in Li Ador Noirrit (declared in `brand.css`).

## Captions

```powershell
scribe -l bn -s caps "03 Export/drafts/draft_v3.mp4"     # or English; on the current draft, so times match the page
python $S/caps_js.py "transcripts/draft_v3.deepgram.caps.json" edit
```
`main.js` calls `Captions.build(tl, window.CAPS, {cuts: window.CUTS, accent: {...}, place: ...})`. The house reveal is built in: per word, rise 0.55 em, blur 6.7 px → 0, fade in over 0.7 s on the After Effects curve, starting 0.08 s before the onset; out per word only when the group doesn't end on a cut. One accent word per line (from the `hero` column); accent words get class `tb` so [textbreak.js](../assets/textbreak.js) can draw the house red glow (`TextBreak.mountAll(document.querySelectorAll('.tb'))` after fonts load). Placement and type rules: [house-motion.md](house-motion.md#captions-word-by-word).

## Check, draft, final

| Step | Command (in `edit/hf/`) |
|---|---|
| Lint, runtime, layout, motion, contrast | `npx --yes hyperframes@0.9.19 check`. Fix every error. For a contrast error on captions, look at that frame: over a bright wall or sky it is real (move the group), while on a word that is still fading in it can come from the reveal's first frames |
| Look at frames | `npx --yes hyperframes@0.9.19 snapshot --at <entrance peak>,<settle>,<last frame>` per new cue, then read `contact-sheet.jpg`. Repeat a time (`--at 4,0,4`) to prove a 3D cue is seek-stable |
| Live preview | `npx --yes hyperframes@0.9.19 preview --background` (Studio, on proxies); `preview --stop` when done |
| Draft | `npx --yes hyperframes@0.9.19 render --fps <fps> -q draft -o "../../03 Export/drafts/draft_vN.mp4"` on proxies, audio from the clips |
| Final, once | after the mix: `media.py finals`, `media.py use finals`, `media.py aroll --audio mix`, then `render --fps <fps> -q delivery --video-frame-format png -o "../../03 Export/<name>.mp4"` |
| Clean | after the export is approved: `media.py clean`, and check the HyperFrames cache (`media.py status` shows `~/.cache/hyperframes`) |

- The final carries the mix as one `<audio>` on the timeline (`--audio mix` mutes the clips), so nothing is muxed afterwards.
- A render pre-extracts footage frames with FFmpeg into HyperFrames' cache. For a long video, watch its size with `media.py status` and clear it after the final.
- A cue that only needs checking is checked with `snapshot`, never rendered on its own.

## Inspect the integrated timeline

Run the available local build, check, snapshot and render commands. Use [Astra audiovisual review](../../edit-video/references/astra-review.md) on the real result, including audio when present. Compare the motion against its exported event times. Keep tests private.
