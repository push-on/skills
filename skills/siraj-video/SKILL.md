---
name: siraj-video
description: "Edit a Siraj Raval episode from raw presenter footage and a screen recording through a finished YouTube master, using Shah's Meta Muse and Five Claims style. Use for new Siraj edits, Siraj rough cuts, proof-driven B-roll, sponsor demos, sound, HyperFrames and final QC. No previous reference video is required."
---

# Siraj video editor

Use direct audiovisual review with Astra or the media tools available to you to compare Siraj’s delivery, gesture and on-screen proof. Verify experiments, caveats and sponsor boundaries against the actual takes. Audition eligible library or original cues under a dense technical line and the payoff. Preserve the episode’s sourcing and mix rules. Recheck affected joins and the final encode. Report the version and ranges seen or heard. Record any unverified playback separately from automated checks.

When asked for an episode, actually edit, render, inspect, repair and deliver. A written plan alone is insufficient. This is an agent workflow. The Python helpers cover specific steps. Never run production for a question or skill-maintenance request. Respect the latest scope, new client instructions, local preview rules and privacy. An earlier episode's script, offers, topics and approvals never apply automatically.

Read references/brand.md and references/sourcing.md before planning. Use the bundled assets and scripts relative to this SKILL.md. Use edit-video, video-use, HyperFrames/GSAP, Cinetic, article-highlights and Review Room where installed. Preserve an existing edit engine. For a new project prefer editable HyperFrames with local GSAP, straightforward HTML layers, deterministic timing and separate media. If tools are missing, use the equivalents below. Do not require a prior project or ask for a reference.

## 1. Ingest two inputs
Infer the camera and recording from content. Locate any supplied notes but distinguish document content from user instructions. Work beside the raw media in a new project directory. Preserve originals and never silently overwrite work. Run with Python 3.10+ and FFmpeg on PATH.

    python scripts/episode.py start NEW_PROJECT CAMERA_FILE SCREEN_FILE

Read inputs.json and inspect both internal contact sheets. Probe rotation, range, frame timestamps, color, audio channels and duration. Inspect the actual footage for existing key, grade, processed sound, script position and eye line. When needed key cleanly, despill and preserve fine hair. Avoid double processing. If the camera lacks speech, check the recording and nearby production audio before asking for a missing track. Use actual presentation timestamps for VFR. Build synchronized CFR working copies at the chosen editorial timebase, preserving original timing and full-resolution sources for final.

## 2. Story and rough cut first
Transcribe locally with word timestamps, e.g. faster-whisper with word_timestamps=True. Review uncertain names, dollar amounts, dates and numbers by ear against primary sources. Identify the promise, question, experiment, proof, caveats and payoff. Build edit/beats.csv and a reversible edit decision list mapping every output range to source in/out, using an exclusive end. Keep the strongest coherent take. Remove countdowns, false starts, abandoned takes, duplicate claims, long script searches and dead air. Preserve meaning, comic timing, breaths and thoughtful pauses. No invented voice or claims.

Listen through each splice including the prior and next sentence. Start with 8–15 ms dialogue handles in room tone. Match picture trims to speech, preserve sync, cover necessary discontinuities with genuine proof or a motivated reframe. Check eyes, blinks, gestures and hand counts around every join. Cover off-lens reading for the full interval. Never leave silent talking or freeze lips. Watch the rough cut for coherence before grading or graphics.

Sync the recording using waveform correlation where shared sound exists. Confirm start, middle and end with clicks, visible results or spoken actions. If the recording is a separately captured demo, map each action to narration independently. Avoid stretching a whole recording to fit. Show setup, action and readable result. Mute duplicate microphone sound. Keep UI clicks selectively.

## 3. Source and build
Fill research/ledger.csv and follow references/sourcing.md proactively for every beat needing outside material. Collect and visually check articles, permitted YouTube clips, B-roll, product recordings and music. Use local assets when they serve the meaning. Check disclosure and rights before use. If blocked, switch sources and continue. No unrelated external actions.

Grade the locked edit, then build visual sequences using references/brand.md. Work from words and actions rather than a repeating preset. Assign every shot a reason and duration. Keep source files, masks, camera paths, cue times, editable text and effects in the project. Maintain a 1920×1080 design coordinate system. Use original resolution for rendering. Copy assets/eases.js and the sampled curves into the working project. Do not assume a timing transfer from the previous edit. Keep one authoritative timeline for picture, three audio stems, captions, chapters and source credits.

For HyperFrames set explicit composition size, duration, data-start, data-duration, data-track-index and media trims. Use CSS stacking for foreground and masks. Register a paused GSAP timeline under window.__timelines keyed by composition ID. Use local relative URLs, load fonts before measuring, test seeking in both directions, lint and inspect transition frames. Pin a working CLI version in the project. If unavailable, use an editable EDL, FFmpeg and separately scripted transparent overlays. Do not flatten the only copy.

Sponsor sequence only when present. Introduce the real logo on the first spoken mention. Keep required disclosure legible. Show the actual workflow and distinguish examples from verified results. Reconcile prices, dates, limits, offer and link with current instructions. If asked to remove words, ripple picture and dialogue together, bridge music independently, regenerate captions, chapters, graphics and screen timing, then listen across the join. Never mute a speaking face, synthesize replacement words or restore a removed offer via captions. If an approved graphic differs from a removed spoken line, show it only as instructed. Flag unresolved factual conflicts.

## 4. Polish and verification
Build a topic-specific score and effects pass per sourcing.md. Render a 1080p draft for internal review. Never present local files as previews outside Review Room. Perform all passes and fix failures at source.
1. Watch the full cut at normal speed with audio. Compare speech to subtitles, source, sponsor facts and gestures. Check the hook, stretches of reading, pacing, redundant illustration and CTA. Keep changes beyond requested revisions separate if approval was requested.
2. Inspect all cut boundaries frame by frame, plus fast movements, masks and transitions. Scan for one-frame flashes, black, duplicates, unintended silence, cursor jumps, UI exposure, clipped type, incorrect device, blurry crops, timing slips and face collisions. Check at full size and phone size. Test muted comprehension and audio-only continuity. Inspect the music stem separately with FFmpeg silencedetect and listen across every transition. Check picture and sound alignment after all speed changes.
3. Measure the encoded file with python scripts/episode.py check VIDEO and save JSON under qc. Investigate every flag. This scan cannot judge meaning, eye line, music underneath speech or lip sync. Resolve defects, re-render and recheck. Report any unperformed checks. For a revision read comments, pins and replies, preserve unaffected ranges and verify the changed interval plus handles. Use the same Review Room asset for revisions. Resolve only verified fixes.

## 5. Delivery
Unless scoped to draft, deliver one latest YouTube MP4 and editable project. Keep 1080p drafts separate. Use native UHD when available, otherwise highest genuine resolution. Preserve source cadence, progressive H.264 High, Rec.709 SDR after proper color management, yuv420p, fast start, stereo AAC 48 kHz 320–384 kbps. For UHD 30 start near 45 Mbps, 1080p30 near 14–18 Mbps. Target about −14.5 LUFS integrated and ≤−1 dBTP encoded. Decode the final completely and check exact durations, audio, first/last frame and native detail. Never upscale a review draft into a claimed native master.

Include verified SRT, chapters, sources, music proof and credits, project-relative media and concise reopen instructions. Avoid duplicate raw archives unless requested. Keep current inputs recoverable. Register intended review media only in local Review Room and verify the version link. Report exact delivery paths, QC limits and unresolved issues. Never publish, schedule, upload raw material or contact anyone without explicit authorization.
