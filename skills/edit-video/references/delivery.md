# Versions and delivery

## Alternate versions (e.g. two endings)
A promo often needs variants: "Ending A, early bird before 13 Dec" and "Ending B, after 13 Dec". Treat each as its own deliverable sharing everything up to the split.
- **Picture**: build Ending A's EDL from the main one with a script (`make_edl_a.py`): the shared ranges, then the A-only ranges (find the lines in the transcripts), then the shared close. It prints the time shift after the split point.
- **Graphics**: generate the A composition from the main one (`make_ending_a.py hf → hf_early`). Shift every tween and clip at or after the split by the measured shift, and swap the A-only graphics (e.g. the early-bird coupon instead of the "closed" ticket).
- **Audio**: shift SFX cues after the split by the same amount; give A its own dialogue (raw export → user's enhanced file, see edit-sound).
- **Grade**: the same grade on every version (one LUT referenced by every EDL). Propagate only authorized shared changes. Keep any camera bypass active, including inside graphics.
- In the review app each version is its own asset; uploads add versions to it.
- Fixes requested on one version: keep other versions intact unless the brief includes them. Say which versions got the fix.

## Render quality
| Use | Picture | Audio |
|---|---|---|
| Review draft | 1080p, x264 CRF 14 medium (or NVENC cq 12–14), HyperFrames `--quality looks` | AAC 256k |
| Final 1080p (social) | HyperFrames `--quality delivery --video-frame-format png`, H.264 8-bit 4:2:0, ~9 Mbps | AAC 256–320k, 48 kHz, −14 LUFS / −1 dBTP |
| Final 4K (only when asked) | A-roll re-rendered from the camera files at 3840×2160 (grade on GPU if available), b-roll upscaled with Lanczos, HyperFrames `--resolution 4k`, H.265/H.264 8-bit | same |

- 8-bit 4:2:0 MP4 is enough for social media. Don't deliver giant 10-bit or ProRes files unless asked.
- Internally keep float/16-bit until the last encode (edit-color-grade `references/footage-grade.md`).
- For long renders, show a progress bar (frames done / total, ETA, per stage) and use the hardware: parallel segments, GPU encode for intermediates.
- Running two render jobs that share a temp file (e.g. a concat list) in parallel corrupts one: run jobs that share an EDL sequentially, or give each its own temp names.

## Export
- Finals go to `03 Export/` with clear names: `<Project>_<Version>_<Format>.mp4`, e.g. `NI_AI_Video_Mastery_EndingA_early_bird_1080p.mp4`, `..._VERTICAL_1080x1920.mp4`.
- One copy of each final. Don't copy finals into extra delivery folders or the project's top level (`storage.md`).
- Verify each file: `ffprobe` resolution, duration (matches the edit), audio present; spot-check frames at the split points and the opening.
- Use 1080p review versions. Keep requested high-resolution masters separate and verify any explicitly authorized delivery links.
- Update `project.md` with what was delivered (versions, grade LUT, music, loudness).
