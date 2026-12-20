---
name: edit-sound
description: Stage 6 of the editing pipeline. Repairs the dialogue first (Adobe Podcast Enhance, Auphonic or a local chain, each re-synced to 0 ms), then spots SFX and foley on the motion cue times, makes or picks the sounds (the user's library or Earshot), places music, ducks it under the voice and masters to −14 LUFS with mix.py, with Earshot listening checks for what the agent can't hear. Carries the pack's sound rules (low soft whooshes, foley matched to each scene, Vox pen and paper, SFX-only inside animated scenes). Use for noisy or echoey dialogue, enhancing or cleaning the voice, sound design, SFX, whooshes, music choice, ducking, loudness, "the mix sounds off", and syncing sound to animations. Not for: the cut itself (edit-rough-cut) or audio already approved in a locked final (edit-video, review).
---

# Dialogue, SFX and music

Sound is its own pass, after motion is locked: repair the voice, spot the effects on `cues.json`, add the music bed, master. Read [handoff.md](references/handoff.md) for the files. The mix engine and its numbers are in [house-mix.md](references/house-mix.md).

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
| Listen for you | Earshot `match` (is this the sound the hint asked for), `timeline --video --cues` (does sound land on the cuts and cues), `measure` (LUFS, true peak) |
| Into the picture | Save the master as `edit/mix/mix.wav`. The HyperFrames project mutes the footage and puts it on its timeline as one `<audio>` (`media.py aroll --audio mix`), so the single final render carries the sound. For a review before the final, mux onto the latest draft: `ffmpeg -i draft.mp4 -i mix.wav -map 0:v -map 1:a -c:v copy … -shortest -movflags +faststart` |
| Review | Review Room `add_audio` (and the muxed video), notes at time ranges |

**In Claude Code or Codex**, run the repair route the user allowed, Earshot, the mix and the measurements. **In Astra**, write the cue sheet, the repair plan and the music choice; the user or a coding agent runs them.

## Sound psychology

1. **The voice always wins.** Clean, present, in sync. It sits ~15 dB above the music; SFX duck −3 dB under speech. A repaired voice that sounds metallic is worse than a little room tone.
2. **Sound punctuates motion; it doesn't decorate it.** Peak on the fastest part of the entrance. Use no automatic whoosh on every zoom; spot only the moves the viewer should feel.
3. **Light and low beats airy and hissy.** Movement sounds should be soft, full, low-frequency bodies of sound, never thin, high, airy sweeps. Understated matches a premium picture.
4. **Inside animated scenes it is sound design, not music.** Foley and ambience matched to the scene (footsteps, typing, rain, UI ticks, paper, pen, wind). The pack's "no music" rule applies to those scenes; the music bed under the whole edit is separate.
5. **The world tells you the sound.** Vox paper world: pen scratch on a draw-on, marker squeak, a soft pop when a chip lands, paper slides, typewriter ticks. Iman: diegetic sound named per scene (crowd, breathing, wind on paper). White minimal: one soft low whoosh or body on the entrance.
6. **Scale sound to shot size.** A wide shot gets the crowd; a macro gets only breathing.
7. **Music carries emotion; silence carries weight.** Pick by the references (tempo, brightness, energy). Dip before a key line and return gently. Chapter breaks in long-form get a music change with no speaking. Keep a quiet bed under verdicts.

## Method

1. **Repair the dialogue** ([dialogue-repair.md](references/dialogue-repair.md)). Measure the noise floor, pick the route, **ask before any upload**, export the dry stem of the exact cut, repair, re-sync to 0 ms, check length and drift, and name the times the user should listen to. Output: `edit/mix/dialogue.wav`.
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

3. **Make or pick the sounds.** The user's library first. Fill gaps with Earshot ([earshot.md](references/earshot.md)), then check every new sound with `earshot match <file> "<hint>"`; keep only `strong` or `plausible`. Log each file's origin (library, Earshot, recorded) in `mix/cue_sheet.txt` notes.
4. **Choose the music.** Use the user's genre if given; otherwise measure tempo, brightness and energy of the references and pick the closest track. Check rights: a "no copyright" title is not a licence. Line up the track's big hit with the title or end card if you can.
5. **Write `mix/cue_sheet.txt`** in the [house format](references/house-mix.md) and run `mix.py` with `dialogue.wav` as the voice: music around −23 LUFS under the voice, dynamic ducking (−8 dB broadband, a further −6 dB in 250 Hz–4 kHz while the voice talks, 60 ms attack, 350 ms release), no ducking on the end card.
6. **Master** with a limiter, then two-pass loudnorm to −14 LUFS integrated and −1 dBTP, AAC 256–320 kbps at 48 kHz. Report the measured I and TP.
7. **Check what you can't hear.** Level at every cut join stays at or above room tone; each SFX cue is audible but under the voice; the music's speech band drops under speech; the first hit peaks around 0.5 s. With Earshot: `earshot timeline <draft.mp4> --video <draft.mp4> --cues <cues file>` to see that sounds land on their cues and cuts, and `earshot measure` on the encoded file.
8. **Hand back and review.** Write `edit/mix/mix.wav` for the final render; mux onto the draft for review. Ask the user to listen once on headphones and once on a phone speaker, at the times you name.

## QC

- [ ] Dialogue repaired by the route the user allowed, in sync to 0 ms with no drift, no metallic artifacts at the named times; the dry stem kept.
- [ ] Every SFX lands on its motion event (`peak` / `start` / `end` honoured); every new sound passed `earshot match`.
- [ ] Whooshes are low and soft; nothing hissy; booms only on big moments.
- [ ] Animated scenes have foley or ambience matched to the world.
- [ ] Music fits the references, has documented rights and ducks without pumping.
- [ ] −14 LUFS integrated, ≤ −1 dBTP, measured on the encoded file.

## References

- [dialogue-repair.md](references/dialogue-repair.md): routes, permissions, settings, sync and artifact checks
- [earshot.md](references/earshot.md): install, making sounds, film kits, listening checks, limits
- [house-mix.md](references/house-mix.md): voice handling, music, SFX cue sheet format, master chain, checks
