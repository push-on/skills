> Copied from video-edit-pipeline `references/color.md` (the older all-in-one skill, now retired). It names tools this stack no longer uses (Higgsfield, Kling, Seedance, Nano Banana, After Effects, Premiere or Submagic). Read those parts for the intent and build with the tools in this skill's SKILL.md.

# Color

Check client color policy first. A camera bypass takes precedence over every suggested look below.

Goal: natural, premium skin; teal in the deepest shadows; a clean bluish-white background; contrast and sharpness without crushing. See `taste.md` → Color for the accepted and rejected looks.

## 1. Know the source
`ffprobe` every camera file: codec, bit depth, chroma, `color_transfer`/`color_primaries`, and the camera's picture profile in metadata.
- **Log footage** (Sony S-Log3/S-Gamut3.Cine, Canon C-Log, Panasonic V-Log, Apple Log): needs a transform to Rec.709 first. Verify the camera settings or recording profile. Low contrast alone is inconclusive.
- Verify full versus limited range from source metadata and scopes. Use the measured input range and avoid a second conversion. For example, confirmed full range can use `scale=in_range=pc:out_range=pc` into float (`format=gbrpf32le`). Camera brand and codec alone cannot establish range.
- 10-bit 4:2:2 sources: keep the chain at float or 16-bit until the final encode (below).

## 2. The grade is a 3D LUT built in Python
Build a 65³ `.cube` from a script (numpy), versioned `grade_v1.cube`, `grade_v2.cube`, … with its builder `build_lut_vN.py`, so every look can be rebuilt, compared and reverted. The order inside the builder:
1. **Log → linear → Rec.709 display**: the official decode formula for the camera log, then the gamut matrix. Or learn the tone curve from a user-graded still (step 4).
2. **Exposure** (pre-curve), **white balance** in linear (e.g. toward 5200 K).
3. **Contrast**: an S-curve around a pivot, `y + (c-1)(y-pivot)·4y(1-y)` (endpoint-preserving), plus a toe (black floor) and a soft highlight **knee** (shoulder roll-off; desaturate above ~66 % luma).
4. **Secondaries in OKLab** (perceptual, so hue shifts don't bend lightness):
   - **Skin**: qualify hue ~40–70°, keep its natural spread (don't pull all skin to one hue; that erases redness and texture), small lift in the lower mids, control chroma on bright skin.
   - **Shadow teal**: push a/b toward ~195–200° below ~34 % luma, protecting skin.
   - **Cool white**: low-chroma mids/highlights (the wall) toward slate/bluish white.
   - **Warm mute**: tan/orange objects (coat, desk, wood) slightly desaturated when above skin chroma, so skin stays the most saturated warm thing.
   - **Reds**: deep reds rotate slightly toward orange so brand reds don't go magenta.
   - **Cream**: a whisper of warmth in the top highlights (not on the wall).
5. Clip to 0–1 and write the cube.

Measure, don't eyeball: a test script applies the LUT to 3 fixed raw frames and prints OKLab stats for a face crop, a wall crop and the shadows (L percentiles, face L/C/hue, shadow a/b, wall L). Compare against targets in a table before rendering anything.

## 3. Learn from references
When the user gives reference videos or LUT packs:
- Sample frames and measure the same OKLab stats (mid-tone L, face L/C/hue, shadow tint angle, overall chroma, wall L). Put a "v_current vs references → v_next" table in the grade notes.
- Run the user's LUT packs on the same raw frame to see what they do; take what matches the notes.
- Move toward the references **in small steps**. A pass that changed exposure −0.75 stop, sat 0.86 and darkened the wall 22 % at once was rejected as "too much". Keep the previous LUT and go back when told.

## 4. Match a still exactly (the strongest tool)
When the user grades a frame in Premiere/Resolve or sends a photo of the look:
1. `scripts/find_frame.py still.png --raw <folder of camera files>`: finds the exact source clip and time by edge correlation (score ~0.97 for the right frame; a score of ~0.8 means a similar but wrong clip, so check every camera file).
2. `scripts/match_still.py still.png <clip> <time> --base grade_current.cube -o grade_match.cube`: decodes the raw frame exactly as the render does, aligns it, and fits a residual 3D LUT (count-weighted 33³ bins → Gaussian smoothing → confidence fade to the base where there's no data). Pass 1 without `--outlier` (with it, a far-off base throws away 90 % of pixels), pass 2 with `--outlier 0.10`, pass 3 with `--grid 65 --sigma 1.2 --skin-weight 8`. It prints per-patch errors (face, wall, coat, shadows) in 8-bit levels: about 2.5 levels mean error is "exact".
3. If the still has no vignette, render without one.
Remaining small errors on shaded skin usually mean the user's grade used a skin-only qualifier. Say so rather than over-fitting.

## 5. Render chain (16-bit end to end)
`10-bit source → float LUT (gbrpf32le, lut3d interp=tetrahedral) → 16-bit vignette multiply (cos⁴, corners ~0.89, optional) → yuv444p16le unsharp (5:5:0.32) → one dithered step to 8-bit at the encode`.
- Don't drop to 8-bit right after the LUT: that bands gradients.
- GPU option (NVIDIA): libplacebo with `lut=...:lut_type=2`, Vulkan multiply blend, NVENC.
- Rebuild affected camera derivatives only when requested. Keep untouched reference panels and protected layers clean.

## 6. Before/after
Show a side-by-side (reference | ours) at the same frame, plus a face crop at 100 %. Report in numbers ("face hue 51°, shadow tint 200°, wall L 0.49") and in words ("a bit brighter, more contrast, whiter wall").
