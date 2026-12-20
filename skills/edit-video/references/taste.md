# The user's taste

Learned from 100+ timecoded review comments on a talking-head promo (Bangla + English, 40 s, 16:9 and 9:16). Each line is a correction or preference the user actually gave. Read this before any creative choice. Log feedback in the project. Change shared preferences only when asked. Client branding and the current brief take precedence over these examples.

## The overall feel
- **Premium, minimal, creative, not "AI generated".** "This text layout looks bad and AI generated." "It should not look like a website." Fewer elements, bigger, cleaner. Same concept, less text.
- **More icons, less text.** Show ideas visually: a pipeline of icons, a calendar with the date circled, a ticket that locks, a gift that opens. Don't write sentences on screen.
- **Smooth and slow beats fast and busy.** "Animations are not smooth." "Need better animations, smoother, slower." "Too many zoom in/out, keep just one smooth one." Give every animation room: start moves early enough that they finish before the next beat.
- **Everything matches the spoken word.** Graphics appear on the word that names them ("show a visual when he says *this ad*"; the calendar circles 19 on "19"). Captions reveal on each word's spoken onset.
- **Real assets over invented ones.** Real icons from an icon library (Lucide, open source), not hand-drawn SVG. Real clips from the project inside mockups. Real footage of previous events instead of illustrations.
- **Use the references.** When the user gives reference videos, an animation library or a still, study them frame by frame and replicate closely: measure timings, sizes and curves. Don't make up something "inspired by".

## Brand (Narratives / NI sub-brands)
- Colours: **white, black, red** (#b02426 brand red, #ff3b3f highlight, #8e1d1e deep). Dark backgrounds: near-black with a low red glow at the bottom (`DARK_RED` gradient in edit-motion-graphics `references/house-motion.md`). "Make the background darker" for end cards.
- English type: **Helvetica Neue**. Medium (500) for captions and body, Heavy/Black for titles and accent words. **Sentence case, never all caps** in captions. Tight tracking: −0.045em on big text ("reduce tracking").
- Bangla type: **Li Ador Noirrit** (SemiBold for captions, Bold for accents). Helvetica has no Bangla glyphs.
- One **red accent word** per caption line, drawn with the text-break look (red gradient, thin light rim, soft red halo, no shine sweep). Too bright a red was rejected once, then the brighter v16 look was preferred over the "brand-matched" darker one. Keep the v16 look unless told otherwise.
- Logo bug top-right, small, fades out during full-screen graphics and back in on A-roll. On title cards the logo is big (300 px tall on a 1080×1920 frame).

## Captions
- **Big, no shadow box.** "I want big text, no shadows." 96–124 px on 1080p. A soft, barely visible wide shadow or a subtle dark gradient behind the text area is OK when contrast is weak; a visible box or drop shadow isn't.
- **No punctuation** in captions.
- **Placement is designed per shot.** Never cover the face or body. 16:9: split the caption either side of the head, eye level, both groups top-aligned, with an even gap (70 px) to the head. 9:16: at most 2 lines, centred in the band under the chin (about y 1045–1430 of 1920), with a subtle bottom gradient.
- **Grouping by meaning**: "If you want to / learn the same thing". The payoff line can be bigger than the setup.
- Animation: in only, word by word on the spoken onset, the "from bottom" range-selector reveal (60 px rise, blur 20, custom ease; see edit-motion-graphics `assets/captions.js`). An out animation only where a caption doesn't end on a cut, and then the in animation reversed.
- The last caption must finish revealing before the scene changes ("in animation is so slow that when it comes the screen goes away").

## Camera moves and transitions
- Open with **one** crash zoom on the first hit (with a riser into it), then one slow zoom out. **No shake.** Use the user's exact After Effects speed curves when given (edit-motion-graphics `scripts/trace_speed_graph.py`).
- Punch-ins (1.2×) hide jump cuts, anchored on the eyes so the eye line doesn't move.
- **No crossfades between shots** ("don't like this crossfade"). Hard cuts, with a small settle-in punch on the new shot. Hide jump cuts with a light leak (screen-blended orange wipe, peak on the cut, riser plus a subtle whoosh).
- Transitions start early enough to hide unflattering moments (looking down, blinking, reaching).
- Never show a gap or background around a clip: push in (104%) instead of shrinking.

## Scenes that worked (reuse the patterns)
- Talking head shrinks into a card with a white frame and deep shadow, over a darker tilted **wall of portfolio videos** (32 tiles, drifting). Dim and edge-blur the wall, not the card. "Not enough contrast separating main video and background" → white ring + shadow + 50% dim.
- **Icon pipeline** (Hook, Rough cut, Color, Music, SFX, Motion, QC) lighting up in sequence, with the line drawing only after the icons land and reaching the end before the exit.
- **Edit timeline** (V1/V2/A1/A2) building while a red playhead runs START → END.
- **Calendar** card with the date circled in red on the spoken date, plus logo + "WORKSHOP".
- **Full-screen pages** sliding like a camera: a video reference library (9:16 cards, never squashed), a prompt library (6 big video tiles with one-word labels and a copy icon; not a website), a 3D folder whose front opens as skill cards rise, then closes and drops out with its label.
- **Offer**: a premium discount coupon (stub with the logo, notch cut-outs, "EARLY BIRD / Discount / valid till"). No tilted pills, no cartoon birds. The gift box scales 0→100 with motion blur, the lid flies off, and the item scales up out of the box.
- **CTA**: a white pill button with a red arrow disc. A cursor glides in and presses it; ripple, fill, check, shine, with SFX on each.
- **End card**: big logo resolving from blur, URL, an outline JOIN NOW button, everything centred, slow drift, fade to black.

## Sound
- Music should fit the reference genre the user names (hip-hop for this brand). It has energy from frame one and is **ducked properly** under the voice (dynamic EQ, not a static volume drop).
- SFX are **motion sounds only**: air whooshes, risers, impacts, shines, foley for physical objects (lock, card, button). **No UI pops and clicks** except a real button press.
- The crash zoom gets a riser plus an impact/punch whoosh, mixed so the opening peaks on the hit. Light leaks get a subtle whoosh.
- The voice is the user's own enhanced take when provided. Export them the raw dialogue for the exact cut whenever the edit changes, and re-sync their enhanced file to 0 ms.

## Color
- Natural skin above all: "skin too yellow", "contrast too high", "lost skin texture" were all rejections. Skin hue around 47–58°, texture kept, a bit of shine on skin and wall.
- They like: **teal in the deepest shadows**, a bright **bluish-white wall**, deep but not crushed blacks, a creamy highlight roll-off, contrasty and sharp but still natural.
- A grade change too big at once is rejected ("this is too much, ditch it"). Small steps from the approved look.
- When they give a still graded in Premiere or a photo, **match it exactly** (edit-color-grade `scripts/match_still.py`). That beats any theory.
- The same grade goes on every version and on footage reused inside graphics (tiles, mockups, before/after cards).

## Vertical (9:16)
- **Designed for the phone, not the 16:9 frame scaled down.** Every element re-laid out: stacked titles ("AI VIDEO" on one line, MASTERY below), 2-column grids, centred offer/CTA, full-bleed footage cropped on the face.
- Everything important inside the **safe zone**: x 84–936, y 270–1290 for graphics; captions in the reviewer's band under the chin (to y ≈1430).
- Nothing on top of the face. Move graphics and the background clip (shift it up for that one shot) so faces stay visible.
- Bigger captions and bigger logo than in 16:9.

## Process preferences
- Work through comments one at a time and give each real care, but don't stop for approval. Group related verified fixes into one review version.
- Delete or replace versions only when asked; keep a recoverable source and follow the board’s version rules.
- Don't render 4K or a final until asked. The final is 8-bit 4:2:0 MP4 at sensible quality; "unnecessarily heavy" files aren't wanted for social media.
- Document everything: a review log (comment → what changed, per version) and notes on what was used (tracks, LUTs, fonts, references).
