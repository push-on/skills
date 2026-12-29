---
name: edit-sound
description: "Stage 6 of video editing. Use for dialogue repair and alignment, Adobe Podcast returns, music selection, SFX and Foley, voice ducking, mastering, loudness and listening QC. Audition music and effects from the user's authorized libraries against actual picture and speech. Use Earshot for effects assistance, mix.py for the house mix and encoded measurements for verification."
---

# Dialogue, SFX and music

Sound is its own pass, after motion is locked: repair the voice, spot the effects on `cues.json`, add the music bed, master. Read [handoff.md](references/handoff.md) for the files. The mix engine and its numbers are in [house-mix.md](references/house-mix.md).

## Music and effects libraries

Use the project’s authorized music and effects first. Respect existing permissions within their stated scope. Keep original library files unchanged and record the source and usage terms with each cue. When a candidate is unavailable or its use is unclear, keep editing with other cleared choices. Preserve deliberate silence and locked sound. A library permission does not authorize sending private recordings to a service.

## Inputs

- `cues.json` exported from the HyperFrames project's cue list `hf/cue-times.js` (entrance times, kinds, hints), so it matches what was built.
- `placement.md` (style, chapter breaks, the hook, `face` stretches).
- The dialogue for the exact current cut, and any enhanced voice the user already made.
- Diegetic stems kept by edit-broll.
- The user's SFX library and music references.

## Tools

| Job | Tool |
|---|---|
| Dialogue repair | [dialogue-repair.md](references/dialogue-repair.md): Adobe Podcast Enhance (the user runs it), Auphonic MCP, or a local ffmpeg chain; always re-synced and checked against the dry stem |
| Make or pick SFX | the user's library first; otherwise **Earshot** (`earshot make "<words>"`, `earshot sfx render <id> --dur --apex`, film kits), see [earshot.md](references/earshot.md) |
| Cue sheet → mix → master | [mix.py](scripts/mix.py) (voice + music + SFX, dynamic-EQ ducking, −14 LUFS, −1 dBTP) |
| Check joins and cue levels | [analyze_cuts.py](scripts/analyze_cuts.py), RMS per 0.1 s around each cue |
| Technical cross-check | Earshot `match`, `timeline` and `measure` support direct listening and timing checks. Investigate disagreements against the real mix. |
| Into the picture | Save the master as `edit/mix/mix.wav`. The HyperFrames project mutes the footage and puts it on its timeline as one `<audio>` (`media.py aroll --audio mix`), so the single final render carries the sound. For a review before the final, mux onto the latest draft: `ffmpeg -i draft.mp4 -i mix.wav -map 0:v -map 1:a -c:v copy … -shortest -movflags +faststart` |
| Review | Review Room `add_audio` (and the muxed video), notes at time ranges |

Use [Astra audiovisual review](../edit-video/references/astra-review.md) to audition actual performances, authorized music and effects. Compare candidates at matched loudness under the same line and action. Judge groove, mood, masking, fatigue and tails yourself. Earshot helps make and shortlist effects. Use waveform and loudness tools for precision. Run the mix and verify what survives the final encode.

## Sound psychology

1. **The voice always wins.** Clean, present, in sync. It sits ~15 dB above the music; SFX duck −3 dB under speech. A repaired voice that sounds metallic is worse than a little room tone.
2. **Sound punctuates motion; it doesn't decorate it.** Peak on the fastest part of the entrance. Use no automatic whoosh on every zoom; spot only the moves the viewer should feel.
3. **Light and low beats airy and hissy.** Movement sounds should be soft, full, low-frequency bodies of sound, never thin, high, airy sweeps. Understated matches a premium picture.
4. **Inside animated scenes it is sound design, not music.** Foley and ambience matched to the scene (footsteps, typing, rain, UI ticks, paper, pen, wind). The pack's "no music" rule applies to those scenes; the music bed under the whole edit is separate.
5. **The world tells you the sound.** Vox paper world: pen scratch on a draw-on, marker squeak, a soft pop when a chip lands, paper slides, typewriter ticks. Iman: diegetic sound named per scene (crowd, breathing, wind on paper). White minimal: one soft low whoosh or body on the entrance.
6. **Scale sound to shot size.** A wide shot gets the crowd; a macro gets only breathing.
7. **Music carries emotion; silence carries weight.** Pick by the references (tempo, brightness, energy). Dip before a key line and return gently. Chapter breaks in long-form get a music change with no speaking. Keep a quiet bed under verdicts.

## Method

1. **Repair the dialogue** using [dialogue-repair.md](references/dialogue-repair.md). Preserve the exact dry cut. Use the authorized route, check alignment and audition the return against the dry source. Keep preparing music and SFX while any external step is pending. Record the actual treatment and remaining checks.
2. **Read `cues.json`** and assign each cue a sound and a sync mode: `peak` (whooshes, impacts land their loudest point on the event), `start` (pops, clicks, foley, shines) or `end` (risers end on the hit). Give each a level in dBFS peak.

| kind (cues.json) | Default | Earshot starting point |
|---|---|---|
| `whoosh` | soft low whoosh, `peak`, about −26 to −20 | `sfx render whoosh_fast/crisp --dur <move> --apex <peak offset>` |
| `impact` | low soft thud, `peak`; booms only for titles and the end card | `make "a soft low thud"`; `cut_hit` for a title |
| `pop` | soft pop, `start`, quiet | `ui_pop`, or `make "a soft clean pop"` |
| `draw` | pen scratch / marker squeak, `start`, follows the draw duration | `make "a pen scratching on paper"` |
| `type` | typewriter ticks per word, `start` | `make "a typewriter key"`, one take per word |
| `paper` | paper slide, crumple, rattle, `start` | `make "a sheet of paper sliding"` |
| `ambient` | room tone, rain, crowd, wind under the scene, faded in and out | `make "<the scene's ambience>"`; `find` the best stretch of a long recording |
| `riser` | `end`, into a hit or chapter reveal | `reverse_swell` |
| `hit` | music hit or boom, `peak` | from the music track first |

3. **Make or pick the sounds.** Use the library first and [Earshot](references/earshot.md) for gaps. Compare attack, weight and tail at the actual picture cue under speech. Investigate weak automatic matches. Log origin, time, level and rationale in `mix/cue_sheet.txt`.
4. **Choose the music.** Follow the requested genre or infer it from the reference. Audition likely library beds against the same opening, dense dialogue and payoff. Match listening levels and compare tone, cadence and space for speech. Use tempo and tags for shortlisting. Spot the strongest change against a meaningful visual beat. Check edits, loops and tails in context.
5. **Write `mix/cue_sheet.txt`** in the [house format](references/house-mix.md) and run `mix.py` with `dialogue.wav` as the voice: music around −23 LUFS under the voice, dynamic ducking (−8 dB broadband, a further −6 dB in 250 Hz–4 kHz while the voice talks, 60 ms attack, 350 ms release), no ducking on the end card.
6. **Master** to the delivery specification. The default chain starts with a limiter, then two-pass loudnorm to −14 LUFS integrated and −1 dBTP, AAC 256–320 kbps at 48 kHz. Report the measured I and TP.
7. **Check the encode.** Listen through the quietest words, busiest transition, room-tone joins and last fade. Compare actual sound onsets and tails with picture and check timing, speech-band ducking, loudness and true peak on the delivered track. Verify against the project targets.
8. **Hand back and review.** Write `edit/mix/mix.wav` for the timeline. Preserve the separate stems, the versioned mix and cue sheet. Verify the mux contains the intended mix once. Report the version, actual listening coverage and any required physical-device or full-playback checks still open.

## QC

- [ ] Dialogue repaired by the route the user allowed, in sync to 0 ms with no drift, no metallic artifacts at the named times; the dry stem kept.
- [ ] Each chosen effect lands on the intended motion event and clears nearby speech. Cross-check suspect cues with the picture, isolated effect and mixed track.
- [ ] Whooshes are low and soft; nothing hissy; booms only on big moments.
- [ ] Animated scenes have foley or ambience matched to the world.
- [ ] Music fits the references, has documented rights and ducks without pumping.
- [ ] Verify the actual delivery targets on the encoded file. House defaults apply only without a project specification.

## References

- [dialogue-repair.md](references/dialogue-repair.md): routes, permissions, settings, sync and artifact checks
- [earshot.md](references/earshot.md): install, making sounds, film kits, listening checks, limits
- [house-mix.md](references/house-mix.md): voice handling, music, SFX cue sheet format, master chain, checks
