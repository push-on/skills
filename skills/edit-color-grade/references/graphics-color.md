# Colour for graphics, generated stills and scene worlds

The footage grade ([footage-grade.md](footage-grade.md)) is half the job. The other half is making every still, graphic and caption sit in the same world. This file collects the colour rules from every style in the pack. Pick one world per video and write it into `grade/palette.json`.

## Why colour decides attention (the psychology)

- **One accent on a neutral field forces focus.** The eye has one place to go, so the accent works as a pointing finger. Two loud accents fight, and the viewer reads neither.
- **The brightest pixel should be the point of the sentence.** Rank every element (very visible → barely visible) and the luminance hierarchy does the explaining.
- **The grade can tell the story.** The same scene can be warm and golden for the fantasy, then dark red for the reality check. Re-grading one world is a before/after of one decision.
- **Desaturate the crowd to make one person matter.** Everyone else gets darkened (near-invisible) or desaturated (grey, faceless). The subject keeps full colour or an accent outline.
- **The colourway is the constant.** Render style may change between scenes; the palette may not. A past-era scene keeps the colourway but goes brighter and warmer.
- **Printed ink reads as research, screen RGB reads as advertising.** Slightly desaturated, warm, grained colour feels documented. Neon and gradients feel designed.

## The worlds

### Iman (dark cinematic canvas)
- One accent per video plus black and white, on a textured field (doodles, paper grain). Accents seen across the studied videos: red, yellow-gold, purple, teal, blue.
- UI on dark: light text on dark ground, rounded UI cards with a subtle grey gradient, a soft glow on the icon or card that matters, yellow underline strokes with glow for emphasis.
- AI scenes: a dark environment with the main character lit; red-and-black artistic scenes for "reality" beats; teal/orange story scenes.
- Lesson and statement text: one word highlighted in the accent.

### Vox (paper world)
- Foundations, 70–85 % of each frame: paper cream `#F2EFE4` / warm eggshell `#EFEBDD` / cool light grey `#EDEDEA`; ink charcoal `#1A1A1A` (never pure black for text); the B&W photo greyscale.
- One accent per scene, 8–20 % coverage, chosen by meaning:

| Beat | Accent |
|---|---|
| Brand, energy, attention | yellow `#FFD200` |
| Danger, crime, urgency, loss | red `#D0342C` |
| History, warm nostalgia | mustard `#E3A92B` |
| Institutions, data, calm facts | blue `#3E7CC1` |
| Money, geography, growth | teal `#2E6E5E` |
| Stat spotlight, curiosity | orange `#E8722C` |

- Recipe per frame: ~40–55 % paper, ~25–35 % B&W imagery, ~8–20 % accent, ~2–5 % ink/annotation, ≤3 % secondary accent.
- Registers: red on black = danger/crime; blue on cream = institutional/data; yellow on grey = brand/energy; duotone washes = history/politics.
- Team colours for a comparison are locked for the whole video.

### White minimal (short-form)
Pick one and commit for the whole edit:
1. Light off-white with one accent; glossy glass/chrome objects; soft grain and a faint accent wash. Headline in a small dark charcoal-grey sans; one serif accent word in the accent colour with a soft glow.
2. Black-and-white cartoon (moody greyscale, Paperman-like) with one colour as the only pop.

The source skill for this style is missing from the pack. These rules come from what the other skills say about it.

### Short-form design styles
- **Apple Clean:** background `#F5F5F7` (or `#F2F2F7` / white), text `#1D1D1F`, secondary `#6E6E73`, accent blue `#0071E3`, optional purple `#6E40C9`. No glow, no glass.
- **Minimal White Editorial:** cream `#EDE8DC` with a fine dot texture, object fills `#1A1610 → #524E42`, no colour accent at all.
- **B&W Editorial:** the same with zero colour. Use it over footage with a strong colour cast.

### Long-form (Ultimate Editors brand)
- Build palette: deep purple `#07040F`, accent `#7B68EE` / `#A594F9`, white text, glass at 5 % white.
- In-edit palette: light/white ground with a blue (sometimes orange) accent. Match the edit the animation sits in.

### Cinematic generated shots (film grammar)
- Natural light only: contre-jour backlight, camera on the shadow side, atmospheric haze; key light from sky and windows.
- Colour split 60:30:10 (dominant / secondary / accent). In each prompt, say where the window and sun are, what the haze does, and which colour dominates.

## palette.json (output of this stage)

```json
{
  "world": "vox-paper",
  "ground": "#F2EFE4", "ink": "#1A1A1A",
  "accent": "#2E6E5E", "accent_meaning": "money / geography",
  "secondary": "#D0342C", "secondary_max": "3%",
  "texture": "scanned paper grain + faint dot grid",
  "footage_lut": "grade/grade_v3.cube",
  "skin_target": {"hue_deg": 51}, "shadow_tint_deg": 200
}
```

The storyboard stage quotes `ground`, `accent` and `texture` in every prompt. The motion stage writes the same file into `hf/brand.css` as CSS variables (`--ground`, `--ink`, `--accent`, ...), used by the 2D layers and read for the three.js material colours, so nothing is picked twice.
