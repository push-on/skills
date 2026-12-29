# Audiovisual review with Astra and other editing assistants

Use this for the part of the edit the user requested. Preserve the client's brief, locked choices, project format, privacy rules and release checks. A question calls for inspection. A request to edit calls for action in the editable source.

## Judge the result

1. Identify the exact take, edit or review version and what the viewer should hear, see or understand. For reference matching, compare equivalent events at the intended display size and similar listening level.
2. Inspect the actual performance and demonstration. Listen for delivery, overlap, room tone, music and effects. Follow the action across frames and compare the spoken cue to the visible result. Use transcript search and meters to locate trouble, then inspect the media itself.
3. Identify the most consequential weakness and its time range. If there is a defect, change its cause, render an internal test and compare before and after with the same neighboring material. Preserve a stronger earlier take. Stop when the requested checks pass or a genuine limitation prevents further work. Continue independent fixes while a dependency is unavailable.
4. Recheck the exact encode for each requested ending, language and aspect ratio. Use the existing project log for version, time range, what was seen and heard, measurements, action, retest and remaining gaps. A new encode reopens the affected checks and any required complete playback.

## Get evidence in the current session

- Check the active model, tools and inputs. When the host supports audio input, listen to the actual track. If Video Understanding is available, inspect the time-matched picture and sound. A timestamp alone cannot establish what audio arrived.
- For an authorized attachment, start with sparse samples to locate moments, then revisit short intervals at greater density. Follow pagination until the intended range is covered. Inspect rapid actions, masks, text and single-frame faults at source resolution and rate. Use actual media timestamps for precise cuts.
- For private local footage keep extraction local. A connector taking a local path can upload the file. Use only media routes authorized for that source. Never send private files to a separate analysis service just to run a check.
- When video or sound input is missing, try the local method below. If the session can receive only images, continue frame and signal checks, flag unheard intervals and avoid claiming listening. If only audio arrived, keep visual findings open. A missing tool does not turn an authorized execution task into a writing exercise.
- Do not count contact sheets, frame sequences, short listening windows, transcripts, meter readings, automatic matches or successful decoding as uninterrupted synchronized playback. Where a full 1× pass is required, perform it if supported. Otherwise retain that exact requirement as pending. Distinguish physical speaker and headphone tests too. Honor the user's current preview authorization and Review Room rules.

## Local inspection

When useful, run [review_window.py](../scripts/review_window.py) with Python 3, FFmpeg and ffprobe. Use a new private work directory for each sample. Prefer existing accurate project tools if they already provide equivalent evidence.

Run this from the `edit-video` skill folder with absolute paths or paths relative to that folder. The manifest includes the local source path. Keep it private.

```sh
python scripts/review_window.py "cut.mp4" "work/qc/turn-v2" --start 12.25 --duration 4 --fps 5
```

The helper creates `window.json`, numbered PNGs and a source-speed `listen.wav` if audio exists. It never uploads or registers files. Use `--video-only`, `--audio-only`, `--track 1` for the second audio track, or `--fps 0 --edge 0` for all frames at native dimensions in a short range. Audio-only inputs work. Filenames index the sample, not the original frame number. Check timestamps against source PTS for VFR, offsets and unusual edit lists. Use native sources for color, stereo, phase, high-frequency detail, exact sample alignment and loudness.

**Complete the observation.** Read the manifest, inspect the frames and send the matching WAV bytes through the host’s authorized audio input if supported. Never print encoded media as text. Listen across both sides of each join. Compare visible and audible events at their timestamps. Extraction alone leaves creative review pending.

## Sound decisions

For edits that need sound design, audition authorized music and effects from the project library. Respect silence, dialogue-only requests and approved mixes. Compare options in the same scene at similar listening levels. Judge emotional direction, pulse, vocal competition, repetition and tails. Place effects against visible contact or change. Earshot can generate effects and flag mismatches. Measure gain, clipping, timing, drift and ducking. Verify that the intended mix is present in the final encode.
