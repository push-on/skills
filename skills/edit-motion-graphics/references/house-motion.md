> Copied from video-edit-pipeline `references/motion.md` (the older all-in-one skill, now retired). It names tools this stack no longer uses (Higgsfield, Kling, Seedance, Nano Banana, After Effects, Premiere or Submagic). Read those parts for the intent and build with the tools in this skill's SKILL.md.

> **Stack note:** the house look, values and recipes below are current: the stage skills build them in HyperFrames + GSAP too. Two things changed. The project is the one whole-edit page in [hyperframes-project.md](hyperframes-project.md): footage is referenced per EDL range by `media.py` (not a rendered `aroll.mp4`), the caption code is packaged as [captions.js](../assets/captions.js), and the final render carries the mix, so nothing is muxed afterwards. And the two CSS-3D recipes ("Shot → card → wall" with `rotateX`, "3D folder" with `rotationX`) are banned: build them in three.js ([recipes-3d.md §6](recipes-3d.md#6-the-two-old-css-3d-house-recipes)).

# Motion graphics and captions

Everything moving is built as an HTML page animated with **GSAP** and rendered to video by **HyperFrames** (edit-video `references/setup.md`). Never use a Python/PIL compositor or ffmpeg drawtext for designed motion: it can't do smooth easing, motion blur or proper Bangla shaping, and the user rejected it.

## Composition layout
```
02 Project files/edit/hf/
  index.html            one timeline for the whole video (data-composition-id="main")
  assets/vendor/        gsap.min.js, CustomEase.min.js, lucide.min.js
  assets/lib/eases.js   house curves (copy from the skill's assets/eases.js)
  assets/footage/       aroll.mp4 (graded, with punch-ins), aroll_flat.mp4 (graded, no punch-ins, for camera moves), b-roll cuts
  assets/brand/ fonts/ icons/ cards/ creators/ broll/
```
- The A-roll is a `<video>` inside a `#cam` div. Camera moves (crash zoom, card shrink, zoom-through) animate `#cam`, not the footage. Use `aroll_flat.mp4` where a designed move happens, so EDL punch-ins don't stack with it.
- Each layer is a `.clip` with `data-start` / `data-duration` (videos also `data-media-start`). One `gsap.timeline({paused:true})` registered as `window.__timelines["main"]` after fonts load.
- Rendering: `npx --yes hyperframes@0.9.19 render --fps 24000/1001 --quality looks -o mograph.mp4` (match the source fps exactly). Then mux the mixed audio (edit-sound).
- Check with `snapshot --at t1,t2,...` (footage may show black in snapshots; graphics positions are what you check) or a draft render plus frame grabs.

## House curves (assets/eases.js)
```js
gsap.registerPlugin(CustomEase);
CustomEase.create("nmSoftOut", "M0,0 C0.2,0 0.05,1 1,1");   // cards and labels sliding in
CustomEase.create("nmMoveSoft", "M0,0 C0.65,0 0.25,1 1,1"); // gentle repositions, camera moves
```
`expo.out` for entrances and pops, `expo.in` for exits, `expo.inOut` for A→B moves, `sine.inOut` for slow drifts and fades. Slower and smoother is the default; the user often asks for that and never for the opposite.
**The user's own After Effects curves:** when they send speed-graph screenshots, trace them exactly with `scripts/trace_speed_graph.py` (it reads the curve pixels, integrates speed into progress and prints a `CustomEase` path). A two-handle bezier can't reproduce a sharp AE curve. Keep their frame count (e.g. 40 f at 30 fps = 1.333 s) and place the curve's peak speed on the sound hit.

## Captions (word by word)
Data: word onsets from the transcript (scribe/Deepgram word times), checked against the waveform. With scribe, start from `scribe -l bn -s caps <video>`: it writes `<name>.deepgram.caps.json`, the captions already grouped (`[{t0, t1, lines: [[[word, onset], ...], ...]}]`: 2 lines, no punctuation, English words in English letters like `workshopটা`), ready to paste in as the `CAPS` list. Then listen and fix the few misheard words, and add size and accent words.
```js
// AE "from bottom" range-selector reveal, rebuilt as an ease (offset influence 0.1/20, selector High -100)
const bez=(x1,y1,x2,y2)=>p=>{if(p<=0||p>=1)return Math.max(0,Math.min(1,p));const c=(u,a,b)=>3*(1-u)*u*((1-u)*a+u*b)+u**3;let lo=0,hi=1;for(let i=0;i<40;i++){const m=(lo+hi)/2;if(c(m,x1,x2)<p)lo=m;else hi=m;}return c((lo+hi)/2,y1,y2);};
const aeOffset=bez(0.001,0,0.8,1), aeSelect=bez(0,0,1,0);
const aeSoften=w=>{const be=0.55,r=1-w;if(r>=be)return w;const f=r/be;return 1-be*f**3*(3-2*f);};
const aeReveal=p=>1-aeSoften(aeSelect(1-aeOffset(p)));
// per word: from {opacity:0, y:0.55*fontSize, filter:"blur(6.7px)"} to {opacity:1, y:0, blur 0}, 0.7 s, ease aeReveal, start = onset - 0.08
// out (only when the caption doesn't end on a cut): reverse it per word in reading order, 0.32 s, 0.03 s stagger
```
Style rules (edit-video `references/taste.md`): Helvetica Neue Medium 96–124 px, sentence case, −0.045em, #ebebeb, no punctuation, no box, no visible shadow. One red accent word per line. Bangla: Li Ador Noirrit SemiBold/Bold.
Placement (16:9): measure the head bounding box in that caption's frames. Left group right-aligned 70 px before the head, right group 70 px after it, both top-aligned on the eye line. Keep a no-text column over the head and body. For 9:16, see edit-video `references/vertical.md`.
Red accent words: draw them with the text-break WebGL renderer (`assets/textbreak.js`, `TextBreak.mountAll(document.querySelectorAll(".tb"))` after fonts load). It's a red gradient (#ff3434→#ae0000) with a thin light bevel rim and a multi-scale red glow, frozen on the settled frame (no shine sweep), baked to an image per word. Put it on an inner span so the reveal's blur doesn't wipe the glow.
Before uploading, compare against the reference side by side, frame by frame (top row reference, bottom row ours).

## Recipes that worked
- **Opening**: crash zoom into the eyes on the first hit (scale 1→1.36, the user's curve, transform-origin on the eye line), then one slow zoom out back to 1.0. No shake, and no other zooms in the first seconds.
- **Light leak over a jump cut**: orange wipe overlay (rotate to landscape if it's portrait), `mix-blend-mode:screen`, opacity ~0.5, full-orange peak exactly on the cut frame, plus a riser into it and a subtle whoosh.
- **Shot → card → wall**: at the line that names the work, `#cam` scales to ~0.46 with a radius of 54, a white ring and a deep shadow that ease in over 0.7 s. Behind it, a tilted, drifting plane of portfolio videos (rows alternating ±400 px over the section, rotateX 22→10°, 1.25→1.0 scale), with the wall dimmed to 50 %, a soft edge blur (masked backdrop-filter) and a light vignette. The card zooms back to full screen (expo.inOut 0.62 s) only after the sentence ends.
- **Icon pipeline**: 7 Lucide icons in tiles stagger in (nmSoftOut 0.7 s, 0.08 s apart), each lights red in order (0.16 s apart) with a 1.08 pop. The progress line draws after the icons land and reaches the last icon before the exit.
- **Logo moment**: mark spins in (rotation −120→0, blur 16→0, expo.out 0.9 s) with a soft glow; the wordmark slides out from behind it.
- **Edit timeline**: a panel with V1/V2/A1/A2 blocks scaling in left to right, and a red playhead running START→END (nmMoveSoft 0.6 s).
- **Calendar**: glass card, month grid, the date circled red on the spoken number (ring scale 0.3→1), logo + label below.
- **Title card**: logo blur-in, kicker, words rising on their spoken onsets (blur 18→0, expo.out), pill with event and date, slow push 1→1.04, zoom-through exit (scale 1.18 + blur).
- **Full-screen pages**: a 3-page strip the "camera" slides across (expo.inOut 0.8 s), each with an icon + title, minimal content, big media tiles. No website chrome (search bars, stats, chips).
- **3D folder**: a red folder whose front hinges open (rotationX −24°), skill cards rise and fan (±9°). Exit: cards drop in, front closes, folder and label slide down together.
- **Coupon / offer**: stub (logo, red underline) + body (kicker, big word, date line with a calendar icon), notch masks, a shine sweep, a gentle pulse.
- **Gift reveal**: box scales 0→1 (expo.out, origin at the base), lid pops then flies off, the item scales 0→1 out of the box mouth with motion blur and a red glow behind.
- **CTA button**: white pill + red arrow disc. The arrow drops in, a cursor glides in (nmMoveSoft), presses (0.96 scale), then ripple ring, red fill, check, shine. Matching SFX on each beat.
- **End card**: near-black with a low red glow (gradient below), big logo resolving from blur over 1.5 s, URL and an outline JOIN NOW button easing up, a slow 2.4 s drift, fade to black.

Dark brand background (layered radial lights, slow drift):
```js
// base ramp #060606→#0b0909, plus three soft red lights low in frame: #b02426 at (-0.02,1.04), #8e1d1e at (1.02,1.04), #b02426 wide at (0.5,1.10)
```

## Common glitches to check for
- A leftover tween from an older version still animating (cards jumping on exit). Search the timeline for every tween on that element.
- Two caption layers overlapping after a rebuild. Remove the old layer, don't just hide it.
- Icons clipped by their box (lock shackle): `overflow:visible` on the svg.
- A clip shrinking below 100 % shows the background. Push in instead.
- Text appearing before the voice, or still revealing when the scene cuts.
- Squashed media: keep 9:16 clips in 9:16 cards.
