# Vertical 9:16 (1080×1920)

A vertical version is a **new design on the same timeline**, not the 16:9 frame scaled into a tall box (that was rejected). The audio and timing stay identical, so the 16:9 mix muxes straight on.

## Safe zone
All text, logos, buttons and key graphics stay inside **x 84–936, y 270–1290**. This clears Instagram/Facebook Reels (top ~14 % and bottom ~35 % for the caption and buttons), TikTok (right-side buttons ~140 px, bottom caption ~480 px) and YouTube Shorts.
- Captions over talking footage go in the band under the chin, about y 1045–1430, when the reviewer marks it. That's slightly below the strict Reels line, but clear of TikTok/Shorts. Mention the trade-off.
- Footage and backgrounds still fill the whole frame (full bleed).
- Check every scene with `scripts/safe_zone_sheet.py render.mp4 sheet.jpg t1,t2,...`, which draws the zone on each frame.

## How to build it
Generate the vertical composition from the 16:9 one with a script (e.g. `make_vertical.py hf → hf_vert`), so 16:9 fixes flow through. The script:
1. Changes the canvas to 1080×1920 (viewport, `#root`, `data-width/height`).
2. Appends a **9:16 CSS block** that re-lays out each element (positions, sizes, grid columns). It doesn't scale the wide layout.
3. Replaces the few timeline values that are geometry (camera card scale/position, page slide distance `-1920` → `-1080`, pipeline step spacing) with exact string substitutions that **assert** the original exists, so a changed 16:9 file fails loudly instead of silently.
4. Injects helper JS right after the timeline is created: caption re-stacking and per-line fit to the frame width once fonts load (before text-break renders the red words).

## Layout rules that worked
- **Footage**: `object-fit:cover` with `object-position` on the face (compute it from the face x in the 16:9 frame). The crash-zoom pivot moves to the eyes in the tall frame. For a shot where a graphic would cover a face, move that one clip (e.g. `top:-170px` with a taller box) so the face clears it.
- **Captions**: at most **2 lines**, centred, built from the 16:9 setup/payoff groups (one group gets split in half by words). ~124 px (bigger than 16:9), each line fitted to ≤960 px. A subtle bottom gradient (transparent → ~55 % black) fades in under them. Captions over a busy wall can sit at the top instead.
- **Camera card**: smaller and higher (scale ~0.42, centre y ~660) so a single row of 7 icons fits under it (96 px tiles, 22 px labels).
- **Title card**: big logo up top (~300 px tall), kicker, then "AI VIDEO" on one line and the accent word on its own line (~160 px), pill below. Start at padding-top ~300.
- **Pages**: 1080 wide each. Grids become 2 columns (prompt tiles 411×231) or 3×2 (9:16 reference cards), inside x 84–936.
- **Calendar**: bigger (≈660 px wide) and lower, with the face visible above it.
- **Offer / gift**: beside the text, under the chin (gift left, "MORE OFFERS FOR / Students" right, 46/120 px). Nothing over the face.
- **CTA, coupon, attendee label**: centred (`left:0; right:0; margin:0 auto` for fixed widths, or full-width flex with `justify-content:center`). GSAP owns `transform`, so don't centre with `translate`: it gets overridden.
- **End card**: logo ~260 px, URL and button stacked, centred.

## Check
1. Fast draft render (`--quality draft`), then a contact sheet of every scene with the safe zone drawn on.
2. Look for: anything outside the zone, anything on a face, text over 960 px, captions over 2 lines, overlaps between elements, squashed media.
3. Do the same for each ending/version.
4. Final render (delivery quality), mux the version's 16:9 mix, and export as `..._VERTICAL_1080x1920.mp4`.
