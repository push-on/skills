# Building and checking inserts

Use the project’s existing software for creative direction, timing, sound and compositing. The optional helper makes silent 16:9 inserts. It takes local source files. The editor or agent verifies online material separately. It does not watch YouTube, identify fonts, transcribe speech, or generate maps and complex physical simulations on its own.

## Start in the installed skill directory

Use Python 3.11–3.14, uv, FFmpeg and FFprobe. The script declares Playwright and PyMuPDF. It uses `ARTICLE_CHROME`, a cached HyperFrames headless shell, or Playwright Chromium. If no browser is available run `uv run scripts/highlight.py browser-install`. Keep outputs in the project. In PowerShell set `$project` to the current edit’s working directory before using these commands.

```powershell
$h = (Resolve-Path .\scripts\highlight.py).Path
python scripts/looks.py --job compare
python scripts/looks.py --id 110 133 194
uv run $h study "$project\approved.mp4" --at 1.2 1.8 2.5 --region 0.05 0.12 0.9 0.7 --out "$project\observations.json"
uv run $h find "$project\capture.html" --claim "rapidly disintegrating" --selector h1
```

`study` samples a normalized x, y, width, height region. Inspect its frequent colors and area changed after 250 ms against the actual footage. Use `--at 0` for a still. `find` ranks local HTML, PDF, text or Markdown candidates by word overlap and flags some numerical, scope and polarity mismatches. Check adjacent sentences yourself. A text file is for research. Capture the original for the visual.

## Prepare and render

This example requires an authorized saved copy of [the MIT News article](https://news.mit.edu/2025/astronomers-discover-planet-thats-rapidly-disintegrating-producing-comet-tail-0422) with its styles. Use its real heading and punctuation. Set the timeline frame rate and cue values from the edit.

```powershell
$article = Get-Content -Raw -Encoding utf8 .\assets\examples\sources.json | ConvertFrom-Json
uv run $h prepare "$project\capture.html" "$project\headline" --selector h1 --quote $article.mit.quote --credit "MIT News" --locator $article.mit.url --intent headline --mark "rapidly disintegrating" --beats 1.4 --density 4 --fps 24 --duration 4.75
uv run $h render "$project\headline\shot.json" "$project\insert.mp4"
uv run $h render "$project\headline\shot.json" "$project\check.png" --at 2.7
uv run $h render "$project\headline\shot.json" "$project\overlay.mov" --alpha
uv run $h restyle "$project\headline\shot.json" "$project\alternative" --brand reportage
```

Use `restyle` for a single measured excerpt. It keeps the source and cue times and creates a separate editable manifest. Verify that the new composition still fits. Rebuild paired examples with `pair`. Use `--brand siraj` during prepare for the original compositor. Render defaults to H.264 1920 × 1080. Alpha MOV is ProRes 4444. `--width 3840` is for a requested final with enough source resolution. Recompose other aspect ratios in the project.

### Source and timing controls

- HTML loads in an isolated 1280 × 720 viewport with local resources. Page scripts and external requests are blocked. Check any missing images, fallback fonts, clipping and occlusion. Choose a unique `--selector` or use `--occurrence` starting at 1. Increase `--density` for closeups.
- PDF uses `--page` starting at 1. Coordinates are PDF points. Compare OCR against the printed pixels. For scans, use a verified PNG or JPEG with `--units W H`, one `--rect X Y W H` per line, and an intact `--lines X Y W H` crop. Use the exact visible `--quote`, credit and locator. Use `--start` and `--focus` for controlled framing. Every box uses the same coordinate space.
- Give `--spoken` the narration and `--intent` one of auto, quote, headline, amount, compare, condition, correction, steps or context. Context suppresses the mark. Automated phrase suggestions use English text patterns. Read them before rendering. Never lose a negative, bound, currency, unit or time window.
- Use repeated `--mark` in voice order with `--beats` in local seconds, or `--cues` per visual run. For precise control use `--marks` with JSON such as `[{"phrase":"more than doubled","at":1.2},{"phrase":"since 1900","at":2.54}]`. The optional `n` picks an occurrence within the quote. `spoken` maps a narration phrase to its exact printed counterpart. `--words` takes a list of word objects with `word` and `start` in seconds. Subtract the timeline start via `--origin`. Missing matches are provisional. Verify by ear.
- Choose panel, lift or strip via `--mode`. Use `--host-space` with a page, `--dark` for light text on dark paper and `--lift-at` for lift timing. In the editable manifest `cues` drives the visual marks. Keep `groups` aligned if editing cue metadata. Re-prepare when the source changes.
- `--plate` takes approved local artwork. Use `--photo-credit` for attribution. `--photo-mode focus` illustrates stabilization and focus in steps, `subject` frames a centered subject on black in clipping and `horizon` frames a right-side subject for image. Inspect the crop. `--reverse-title` is for an isolated monochrome title on a dark photo. `--masthead` requires the real header crop from the same publication with a tight headline crop.
- To join separate excerpts, prepare two single-mark shots from the same publication with identical locator and credit. Use `uv run $h pair FIRST.json SECOND.json NEW_FOLDER --label "Time on Venus" --beats .48 1.78 --duration 5.75 --chart --names Rotation Orbit`. The example requires the two actual ESA values including Earth days. Only confirm `--chart` after checking comparable measures, units, periods, bounds and meaningful zero. Omit the chart and names for two actions. Use separate credited shots for different publications.

### Brand handling

Copy `assets/brands/custom.json` as `article-brand.json` into the parent of the shot folders. Replace its values using the client’s guide and observed examples. `--brand` explicitly overrides that file. Otherwise the fallback is neutral. Use `by_intent` to vary the narrative device inside one identity. Built-in profiles in `assets/brands/profiles.json` are starting points. Face names must resolve locally. Bundled Latin fonts have their licenses beside them. Check actual glyphs, direction and script coverage. The helper cannot infer authorization or visual approval.

