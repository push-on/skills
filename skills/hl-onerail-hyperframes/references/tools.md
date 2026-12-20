# Portable build and delivery

## Install

Extract the entire folder named `hl-onerail-hyperframes` to `~/.codex/skills/` or a project's `.agents/skills/`. A fresh Codex session can invoke `$hl-onerail-hyperframes`. The examples below run from the skill root. Replace the output paths with fresh directories in the edit workspace. Paths with spaces work when quoted.

Use Python 3.10+ and run `npm install --no-save gsap@3` in this skill directory, or set GSAP_DIST to an existing GSAP dist directory. Rendering additionally needs FFmpeg and FFprobe on PATH, Playwright, Pillow and Chromium. Use a local virtual environment. On Windows, use the environment's Python even when activation is unavailable.

```sh
python -m pip install -r scripts/requirements.txt
python -m playwright install chromium
python scripts/scene.py list
```

For offline rendering, preinstall the tools and browser. Alternatively set `HL_CHROMIUM` to the absolute executable of an existing Chromium or Chrome Headless Shell. GSAP must be available locally before creating scenes.

## Create a scene

```sh
python scripts/scene.py 06 "../Two teams"
python scripts/scene.py 06 "../Two teams v2" --brief "../teams.json"
python scripts/scene.py W18 "../Evidence" --brief "../article.json"
```

All generated folders contain index.html, DESIGN.md, scene.json and local dependencies. Open the generated project in HyperFrames or use the renderer below. Edit index.html for bespoke animation. The HTML timeline is authoritative. Keep scene.json synchronized if changing timings manually. Preserve SVG IDs referenced by scripts and any nested transforms on moving groups.

Example teams.json using the interview's original figures and frame cues

```json
{
  "text": {"n1":"110","a":"Engineers","n2":"90","b":"Delivery support"},
  "cues": {"n1":9,"a":21,"n2":70,"b":94},
  "frames":194
}
```

Use the field IDs from [the scene map](scenes.md). Missing fields retain the source values. Inspect all copy before delivery. Cues override literal `write('id', frame, ...)` calls only. Update related icon, line and fade timings in HTML so they stay synchronized. Scene 03 uses `"onsets":[118,150,175,198]` for its four options. Complex sequences use explicit GSAP or loops. Extend a hold with frames. Shortening an explainer requires reworking the cue block and duration together in HTML.

## Build a new clipping

Run `python scripts/scene.py W18 "../New paper" --brief "../article.json"`. Supply the actual unmodified page capture as PNG, a visible publisher credit, the source URL and the precise evidence rectangle. Measure rectangles in the screenshot's native pixels as [left, top, width, height]. The image path is relative to the JSON. A working example for the user-provided 3840 × 2160 Census screenshot, copied next to the brief as census.png, follows.

```json
{
  "article": {
    "publisher":"U.S. Census Bureau",
    "source":"https://www.census.gov/library/stories/2022/04/ecommerce-sales-surged-during-pandemic.html",
    "png":"census.png",
    "crop":[850,1048,2100,235],
    "marks":[[1925,1070,984,58],[869,1133,326,62]]
  },
  "highlight_frame":25,
  "frames":144
}
```

Read and verify the visible quote in context. Exclude ads and browser controls. Preserve numbers, punctuation and qualifiers. Use separate marks for consecutive lines. When adapting a coloured publication, match the paper background to its margins. For a claim with no supplied or verified evidence, use a text diagram or leave a clear sourcing note outside the picture. Keep publication rights status in the edit notes.

## Test and export

```sh
python scripts/render.py "../Two teams" "../Evidence"
python scripts/render.py "../Two teams" --out "../Two teams proof.mp4"
python scripts/render.py "../Two teams" --out "../Two teams master.mov"
```

The check samples the timeline in Chromium, blocks remote HTTP assets and checks dimensions, timing and alpha endpoints. It catches some out-of-bounds labels. Always inspect the actual longest line, overlapping shapes, text collisions and motion against the spoken cue. The renderer advances the paused GSAP timeline at exact frame times with callbacks enabled so routes and spinning wheels follow the same clock. Use fresh output names. If an interrupted render leaves a .rendering file, use another version name.

- MP4 is a silent 1920 × 1080 H.264 review on dark neutral backing. Deliver review through the project's review system. Check alpha transitions composited over the intended footage when available.
- MOV is a silent 3840 × 2160 ProRes 4444 master with alpha, BT.709 and 24000/1001 fps. Use full-length inserts on a free track above the interview. Hide any duplicate article layer underneath. Keep the editorial out point exclusive. Confirm that transparent article endpoints reveal the intended shot and the explainer hold cuts cleanly.
- Check the first frame, wipe, all terms and numbers, final reading hold and last frame. Watch a normal-speed pass for uneven acceleration and motion that fights the words. Confirm the order of statements against the current edit. Check technical output with FFprobe. Record frame counts and changed cues with the new version.

