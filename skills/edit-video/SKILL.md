---
name: edit-video
description: "Start here for full video edits, resumed projects, review feedback, version comparisons, audiovisual QC, tutorials, Shorts, alternate endings, export and handover. Routes the six editing stages, including direct media review with GPT-6.3 Astra when available. For a single-stage request use the relevant editing skill."
---

# Video editing with Shah

Own the requested edit through verification. Use the actual takes, feedback and reference clips to identify the viewer’s question and the moment that answers it. Follow [Astra audiovisual review](references/astra-review.md) from intake to encode. Repair weak moments in the editable source and recheck adjacent shots. For each deliverable, separate what was seen, heard and measured from any pending full playback. Keep routine decisions autonomous within the brief.

One editing workflow for new cuts and existing projects. This skill handles intake, review, versions, delivery and handover. Each creative pass is its own stage skill, sharing one set of handoff files (`references/handoff.md` in every stage). The current request decides where to start and stop. Keep durable client material in the project. The rules here govern older examples and defaults in supporting files.

## Route the request

| The request is about | Use |
|---|---|
| Story, hook, takes, the cut, "where should animations go", density | **edit-rough-cut** |
| Footage grade, matching a still, LUTs, the palette for graphics | **edit-color-grade** |
| GPT Image stills, prompts, layered stills, chapter cards as images | **edit-storyboard** |
| Finding, licensing or placing B-roll footage | **edit-broll** |
| Motion graphics, text, captions, 3D, the HyperFrames project and its renders | **edit-motion-graphics** |
| Dialogue repair, SFX, music, ducking, loudness | **edit-sound** |
| Setup, intake, review rounds, versions, 9:16, export, packaging, or a whole edit end to end | this skill |

For a whole edit, run the stages in that order. Each stage reads the earlier stages' files and writes only its own.

## Pick the right starting point

- **A question or prompt.** Check the actual source, render, log or client wording. Distinguish "was it enhanced?" from "enhance it." For reusable prompts use [prompts](references/prompts.md). Do not change media for a question.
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
| Intake | [Setup](references/setup.md) only as needed. Probe originals and backups. Record client instructions, notes, required deliverables and licenses. Preserve the current folder layout. For new work use 01 Assets, 02 Project files and 03 Export within the project's edit folder. Reference source files in place. |
| Understand | [Pipeline](references/pipeline.md). Identify takes, sync clocks and drift, transcribe with word timings, separate scratch, screen and dialogue, study approved references. Reuse accurate transcripts. |
| Rough cut and placement | **edit-rough-cut**. Video Use for dialogue, story by role, `placement.md` for every visual. Verify the rough before polishing. |
| Picture | **edit-color-grade** only where permitted. |
| Stills and B-roll | **edit-storyboard** and **edit-broll** for the cues that need them. |
| Story and motion | **edit-motion-graphics**, one HyperFrames project for the whole edit; [vertical](references/vertical.md) for 9:16. Inspect moving face mattes, captions, privacy and safe zones. |
| Sound | **edit-sound**. Repair authorized dialogue before the mix, then SFX, music and the master. Never claim noise removal from loudness normalization. |
| Polish and review | Separate story, picture, audio and delivery checks in [tutorials](references/tutorials.md). Use [Review Room](references/review.md) for every user-facing media preview. 1080p drafts preserving aspect ratio, including 1080×1920 vertical. Keep higher-resolution masters separate. |
| Deliver | [Delivery](references/delivery.md). Conform only requested finals from the verified timeline, check the actual encode, name versions clearly and keep one copy per output. Cross-check edits against the approved review with [check_revision.py](scripts/check_revision.py). |
| Handover | [EditPack](references/editpack.md). Preserve the full source set and editable work. Verify dependencies and inventory before calling the project portable. |

Use the project's real component library, LUTs and SFX when supplied. Check previous packed project media for matching components. Record selected dependencies using portable paths. Do not copy entire libraries.

## Keep the work recoverable

Maintain 02 Project files/edit/project.md plus the review log. Track source IDs, time maps, applied transforms, actual enhancement settings, cue sheets, review URLs and version decisions. Snapshot small scripts, EDLs and compositions before risky edits. Give short updates at meaningful milestones. Continue within scope without inventing approval stops.

Keep all raw files, including unused takes, backups and screen captures. Include relevant client messages, instructions, original skill versions, tools, artwork, edit sources and a reproduction command. Keep private records out of public reviews. Never copy project trees into agent output folders. Use one package on the project drive at final handover, check existing archives and free space first. A final-only export, draft or revision does not require another full ZIP. If the user is reducing storage, report net size before making another full copy. Never delete sources, overwrite an approved export or empty a recycle bin as a side effect.

## Bundled tools

Resolve these paths from this skill. Check each program's dependencies and `--help` before use.
- [check_setup.py](scripts/check_setup.py): OK / MISSING table for this machine with the install command for its OS (keys shown only as set / not set)
- [check_revision.py](scripts/check_revision.py): compares two equal-length CFR exports for unexpected audio or picture changes outside allowed times ([review](references/review.md) has the commands and limits)
- [safe_zone_sheet.py](scripts/safe_zone_sheet.py): contact sheet of a 9:16 render with the safe zone drawn on
- [editpack.py](scripts/editpack/editpack.py) (Python 3.11+): consolidates a finished project, checks duplicate content and verifies the handover in place

The stage tools live in their stages: cut scripts in edit-rough-cut, LUT matching in edit-color-grade, the HyperFrames project scripts in edit-motion-graphics, `mix.py` in edit-sound.
