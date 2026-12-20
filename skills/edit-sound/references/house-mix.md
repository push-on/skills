> Copied from video-edit-pipeline `references/sound.md` (the older all-in-one skill, now retired). It names tools this stack no longer uses (Higgsfield, Kling, Seedance, Nano Banana, After Effects, Premiere or Submagic). Read those parts for the intent and build with the tools in this skill's SKILL.md.

# Sound: voice, music, SFX, master

Build the final audio in Python (`scripts/mix.py`) from separate stems, then mux it onto the picture. Never mix inside the motion-graphics render.

## Voice
- The dialogue comes from the cut (one continuous track, 100 ms equal-power crossfades; see recipe.md). Light cleanup: high-pass ~80 Hz, gentle de-noise only if needed.
- **The user may enhance the voice themselves** (e.g. Adobe Enhance or another tool). When the cut changes, export the raw dialogue for the exact current cut (`02 Project files` → hand them the WAV), wait for their enhanced file in `01 Assets/05 Voice Overs`, then re-sync it: cross-correlate against the raw cut, trim the offset (it often comes back ~10 ms late) and confirm 0 ms. Use their file as-is from then on.
- Alternate endings/versions: export a raw dialogue per version. Don't splice their enhanced voice with raw camera audio unless there's no other choice; if you must, EQ- and level-match the raw piece to the enhanced voice on a sentence both contain.

## Music
- Choose by the references: measure tempo, brightness and energy of the user's reference videos and pick the closest library track. If the user names a genre ("something hip-hop"), that wins. This brand: hip-hop around 100–110 BPM, energy from the first frame.
- Level the bed around −23 LUFS-ish under the voice, then **duck dynamically**: an STFT dynamic EQ driven by speech activity, −8 dB broadband plus a further −6 dB in the speech band (250 Hz–4 kHz) while the voice talks, 60 ms attack and 350 ms release (no pumping). The voice sits ~15 dB above the bed.
- No ducking on the end card: lift the music ~+3.5 dB into the final hit, then fade out over ~1.3 s.
- Line up the track's big hit with the end card or title if possible (offset the start).

## SFX (motion sounds only)
Spot each effect to a picture event with a **sync mode**: `peak` (the loudest point lands on the event: impacts, whooshes), `start` (shines, clicks, foley) or `end` (risers end on the hit). Give each a level in dBFS peak. Example cue sheet (seconds):
```
riser_bright   0.50 end  -23   # into the crash zoom
synth_riser    0.50 end  -19
punch_whoosh   0.50 peak -16   # the hit
low_impact     0.50 peak -17
airy_whoosh    0.75 peak -28   # pull-out after the hit
airy_whoosh    3.08 peak -27   # subtle whoosh riding the light leak
flare          3.13 peak -21   # light-leak flare on the jump cut
...
boom          37.08 peak -15   # end card
shine         37.20 start -24  # logo resolves
```
- Rules: no UI pops/clicks except a real button press (cursor whoosh → click → tonal "approve"). Whooshes for camera moves and page slides, shines for things lighting up, foley for objects (lock, card, gift lid), booms only for big moments (title, end card).
- Under speech, SFX duck −3 dB.
- Opening loudness: the first hit should peak around 0.5 s. Check the waveform after mixing.

## Master
- Sum voice + music + SFX, then a limiter (`alimiter=limit=0.85:level=false`), then **two-pass loudnorm to −14 LUFS integrated, −1 dBTP**, AAC 256–320 kbps at 48 kHz.
- Report the measured `I` and `TP` after each mix (e.g. "I=−14.1 LUFS TP=−0.9 dBTP").
- Mux: `ffmpeg -i picture.mp4 -i mix.wav -map 0:v -map 1:a -c:v copy ... -shortest -movflags +faststart`.

## Checks (you can't listen)
- Level at every cut join stays at or above room tone (`scripts/analyze_cuts.py`).
- RMS per 0.1 s around each SFX cue: the cue is audible but under the voice.
- Ducking: the music's speech band drops while he talks.
- Ask the user to listen through once on headphones and once on a phone speaker.
