---
name: video-edit-pipeline
description: Edit and revise videos in Shah’s workflow, from raw footage or an existing timeline through Review Room, finals and portable handover. Use for talking heads, screen tutorials, Shorts, reels, promos, grading, audio repair, motion, captions, timecoded feedback, export checks and EditPack.
---

# Video editing with Shah

One editing workflow for new cuts and existing projects. The current request determines where to start and stop. Keep durable client material in the project. The rules here govern older examples and defaults in supporting files.

## Pick the right starting point

- **A question or prompt.** Check the actual source, render, log or client wording. Distinguish “was it enhanced?” from “enhance it.” For reusable prompts use [prompts](references/prompts.md). Do not change media for a question.
- **Continue, speed up or fix comments.** Find the exact project, timeline, asset, review version and last decision. Read [review](references/review.md). Resume at the first unfinished step. Keep approved choices, unrelated time ranges and other deliverables intact. Offer a short remaining-work list when requested.
- **Fresh edit.** Read [taste](references/taste.md) for creative decisions, [storage](references/storage.md) and [EditPack](references/editpack.md) for source preservation. Read [tutorials and Shorts](references/tutorials.md) for any presenter, tutorial, screen recording, faceless cut. Check client rules before choosing a transform, face treatment, narration workflow or brand.
- **Export, package or verify only.** Inspect the requested source version and skip creative changes. For a link, check what file the viewer can actually access. An existing correct master saves a render.
- **Improve this workflow.** Incorporate recurring corrections only when asked. Keep episode-specific exceptions in a profile. Never start a video export or project handover for a skills request.

## Decide scope before rendering

Apply the latest explicit user decision to the deliverable it names. Distinguish an adopted client instruction from an example, a quoted message, an old test or a historical approval. When a material conflict remains, ask one specific question and continue independent work. Keep existing Premiere, Resolve, After Effects, HyperFrames, GSAP or other project formats editable. Never make a flattened export the only source for a revision when the project is available.

Use local tools and existing integrations first. Reuse authorized access within its scope. Do not assume permission to upload private tracks, share a library, post replies externally, invite people, create accounts, connect channels, schedule or publish. Get explicit permission before Computer Use on the shared machine. Approval of a cut covers the cut only.

## Work in passes

| Stage | Working method |
|---|---|
| Intake | [Setup](references/setup.md) only as needed. Probe originals and backups. Record client instructions, notes, required deliverables and licenses. Preserve the current folder layout. For new work use 01 Assets, 02 Project files and 03 Export within the project’s edit folder. Reference source files in place. |
| Understand | [Pipeline](references/pipeline.md). Identify takes, sync clocks and drift, transcribe with word timings, separate scratch, screen and dialogue, study approved references. Reuse accurate transcripts. |
| Rough cut | [Recipe](references/recipe.md). Use Video Use when available for dialogue, preserve clean syllables and the screen action, log zoom ranges and anchors. Cut montages for rhythm and continuity. Save the EDL and verify the rough before polishing. |
| Picture | [Color](references/color.md) only where permitted. Compare corresponding frames in consistent viewing conditions. Keep camera, inserts, screens and graphics independent. |
| Story and motion | [Motion](references/motion.md) and [vertical](references/vertical.md). Use real project assets, prior components and licensed B-roll. Visually check each insert. Use cinematic close-ups and minimal words where appropriate. Inspect moving face mattes, captions, privacy and safe zones. |
| Sound | [Sound](references/sound.md). Process authorized isolated dialogue before the final mix. Validate timing and artifacts. Duck music, spot SFX and measure the encoded mix. Never claim noise removal from loudness normalization. |
| Polish and review | Perform separate story, picture, audio and delivery checks in [tutorials](references/tutorials.md). Use [Review Room](references/review.md) for every user-facing media preview. Use 1080p drafts preserving aspect ratio, including 1080×1920 vertical. Keep higher-resolution masters separate. |
| Deliver | [Delivery](references/delivery.md). Conform only requested finals from the verified timeline, check the actual encode, name versions clearly and keep one copy per output. Cross-check edits against the approved review. |
| Handover | [EditPack](references/editpack.md). Preserve the full source set and editable work. Verify dependencies and inventory before calling the project portable. |

Use the project's real component library, LUTs and SFX when supplied. Use local asset folders supplied with the project.

## Keep the work recoverable

Maintain 02 Project files/edit/project.md plus the review log. Track source IDs, time maps, applied transforms, actual enhancement settings, cue sheets, review URLs and version decisions. Snapshot small scripts, EDLs and compositions before risky edits. Give short updates at meaningful milestones, including rough cut and color when requested. Continue within scope without inventing approval stops. Use the optional progress tree only if helpful.

Keep all raw files, including unused takes, backups and screen captures. Include relevant client messages, instructions, original skill versions, tools, artwork, edit sources and a reproduction command. Keep private records out of public reviews. Never copy project trees into Codex outputs. Use one package on the project drive at final handover, check existing archives and free space first. A final-only export, draft or revision does not require another full ZIP. If the user is reducing storage, report net size before making another full copy. Never delete sources, overwrite an approved export or empty a recycle bin as a side effect.

## Bundled tools
Resolve these paths from this skill. Check each program’s dependencies and --help before use. The example renderer is for a compatible talking-head EDL. Inspect its color conversion, default fades and loudness before using it. Keep existing NLE and animation projects native.
- `scripts/check_setup.py`: OK / MISSING table for this machine with the install command for its OS (keys shown only as set / not set)
- `scripts/build_edl.py`: plan.json → edl.json (beats, grade, zoom, eye anchor, breathing space)
- `scripts/analyze_cuts.py`: flags cut edges that land mid-speech; run before every render
- `scripts/render_edit.py` renders simple, already oriented square-pixel SDR BT.709 footage with embedded dialogue. Use a consistent frame rate and aspect across inputs. Resolve relative source paths from the EDL directory. Use a unique -o path for each render. Drafts fit a 1920×1080 landscape or 1080×1920 portrait box. --final preserves source dimensions. Scratch segments are temporary. Save required stems separately. Use the native project for mixed media, separate recorder tracks or other transfer labels.
- `scripts/find_frame.py`: finds which raw frame a graded still or reference came from
- `scripts/match_still.py`: fits a 3D LUT that reproduces a graded still from its raw frame (numpy + scipy + Pillow)
- `scripts/mix.py`: voice + music + SFX cue sheet → dynamic-EQ ducking → −14 LUFS master
- `scripts/trace_speed_graph.py`: an After Effects speed-graph screenshot → exact GSAP CustomEase
- `scripts/safe_zone_sheet.py`: contact sheet of a 9:16 render with the safe zone drawn on
- `assets/eases.js` (house GSAP curves), `assets/textbreak.js` (WebGL red-glow word renderer), `assets/progress_tree.html`

The deeper engines (video-use for transcript-driven cutting, HyperFrames for HTML/GSAP motion rendering, a review app) are installed per `references/setup.md`. If one is unavailable, each reference file names a fallback.

- `scripts/editpack/editpack.py` (Python 3.11+) consolidates a finished project, checks duplicate content and verifies the handover in place.


- `scripts/check_revision.py` compares two equal-length CFR exports for unexpected audio or picture changes outside allowed times. See [review](references/review.md) for commands and limitations.
