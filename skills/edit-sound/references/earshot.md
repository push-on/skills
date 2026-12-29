# Earshot for original effects and technical checks

[Earshot](https://github.com/Leonxlnx/earshot) creates effects locally and helps check timing, levels and sound matches. Check for an existing installation first. Judge each cue by listening with picture and dialogue.

## Install (ask the user first: it downloads code and, for listening, ~1.1 GB of models)

```powershell
pip install torch --index-url https://download.pytorch.org/whl/cpu          # optional, smaller CPU build, before listen
pip install "earshot[listen,mcp] @ git+https://github.com/Leonxlnx/earshot"  # not the PyPI "earshot": another project
earshot doctor --fetch                                                      # downloads the listening models now
claude mcp add earshot --scope user -e EARSHOT_THREADS=3 -- earshot mcp     # optional: the models stay loaded
```
Making sounds needs only the base install (no models). Each listening CLI call loads the models first (20–40 s); for more than a few checks use the MCP server or one Python script (`from earshot import api`).

## Make sounds

```powershell
earshot make "a soft low thud" -o sfx/C04_impact.wav                    # best design from the 922-sound catalogue, a new take
earshot make "three variations of a soft paper slide" -o sfx/paper.wav  # several takes
earshot sfx render whoosh_fast/crisp -o sfx/C07_whoosh.wav --dur 0.8 --apex 0.32   # aimed at a move: loudest moment at 0.32 s
earshot kit init --preset crisp -o sfx/kit.json                          # one sound per role: calm | crisp | minimal | launch
earshot kit render sfx/kit.json --out sfx/kit                            # takes with measured onset, peak and end
```
- **Aim whooshes with `--apex`.** For a `peak` cue, set `--apex` to how far into the file the loudest moment should be, then place the file so that moment lands on the cue time from `cues.json`.
- **Pick a kit per video**: `minimal` or `calm` for white-minimal and Iman, `crisp` for UI-heavy short-form, `launch` for music-led promos. One kit keeps the sound world consistent across cues.
- Name the thing, not the mood: "a sheet of paper sliding" works better than "a satisfying transition".
- What the catalogue lacks, `earshot build` makes from recorded parts (textures of many similar events: crowds of clicks, a campfire). It can't make speech, music or melodies.

## Supplemental checks

| Check | Command | Use the answer |
|---|---|---|
| Is this the sound the hint asked for? | `earshot match sfx/C04_impact.wav "a soft low thud" --alts "a cartoon sound effect" "a cheap synthesizer laser zap"` | use scores to shortlist and recheck weak matches by ear |
| Which of these candidates fits best? | `earshot rank "a soft clean pop" sfx/pops/*.wav` | audition likely choices against the same picture and dialogue |
| Where in a long recording is the good part? | `earshot find ambience.wav "steady light rain on a window" --top 3` | trims (start, end) for an `ambient` cue |
| Does the mix land on the picture? | `earshot timeline draft.mp4 --video draft.mp4 --cues <cues>` | events, loudness and the sync of sound to cuts and cues; fix any cue that misses by more than a frame |
| An annotated picture to read | `earshot sheet draft.mp4 -o sheet.png` | frames, events, spectrogram, loudness on one image |
| Loudness without models | `earshot measure mix.wav` | LUFS, true peak, LRA |

Check `earshot timeline --help` for the cue file format it expects; convert `cues.json` to it if they differ (cue time in seconds and a label per event).

## Limits

- Treat similarity scores, genre and mood labels as hints. Listen for fit, masking and emotion. Document any unheard passages.
- It hears effects, not dialogue quality: use [dialogue-repair.md](dialogue-repair.md) for the voice.
- `earshot llm` uploads audio to Gemini: never use it without the user's explicit OK.
