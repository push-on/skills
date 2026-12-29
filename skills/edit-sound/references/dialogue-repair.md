# Dialogue repair

Repair is the first sound pass: clean the voice of the locked cut before any music or SFX goes under it. A good repair is invisible. A bad one sounds metallic, swallows breaths and consonants, or drifts out of sync, so every route below ends with the same checks.

## When to repair

Measure before deciding. Run [analyze_cuts.py](../scripts/analyze_cuts.py) on the cut, and measure the noise floor in the pauses:

```powershell
ffmpeg -hide_banner -i "edit/mix/dialogue_raw.wav" -af "silencedetect=n=-32dB:d=0.4,astats=metadata=1:reset=0" -f null - 2>&1 | Select-String "silence_|RMS level dB|Noise floor"
```

| What you find | Route |
|---|---|
| Quiet room, floor below about −60 dBFS, no hum | Light local chain only (high-pass ~80 Hz, gentle de-ess) |
| Steady hiss, AC, fan, fridge, light room echo | Adobe Podcast Enhance or Auphonic |
| Loud or changing background (street, café, music) | Adobe Podcast Enhance |
| Hum at 50/60 Hz and harmonics | Local notch filters first, then a service only if needed |
| Clipping, wind blasts, a mic hit | Flag it to the user: repair can soften it, not restore it |

The user may already enhance the voice themselves. Ask before sending anything anywhere.

## Export the dry stem

1. Export the raw dialogue for the **exact current cut**: one continuous track, the cut's 100 ms equal-power crossfades, same start and length as the picture, 48 kHz WAV 24-bit, to `edit/mix/dialogue_raw.wav`.
2. Keep it. Every repaired file is checked against it, and it's the fallback.
3. A recut means a new dry stem and a new repair. For a long project that may be recut often, repair each source take once instead and point the cut at the repaired takes; say which you chose in `project.md`.

## Routes

Cloud voice processing needs authorization for the service and exact files. Reuse existing permission within scope. Keep dialogue isolated, record the actual settings and follow the chosen operator workflow. Local library authorization applies separately.

### Adobe Podcast Enhance (the user runs it)

The user's own choice for most videos. It runs in the browser on their account, so the agent never uploads it.
- Hand the user `dialogue_raw.wav` and the settings: **Speech 50 %, Music 10 %, Background 10 %** (the house defaults), unless the client says otherwise.
- Process each independent dialogue take once. A Short cut from the enhanced long version inherits its dialogue.
- The returned file goes to `01 Assets/05 Voice Overs/`. Re-sync it (below): it often comes back about 10 ms late.

### Auphonic (the agent runs it, through the Auphonic MCP)

Available where the `auphonic` MCP server is registered. Good for hiss, hum, levelling and loudness, with timing kept for video.
1. `auphonic_check_credits` with the duration. Each job costs at least 180 s; the free plan adds an audible jingle. Tell the user the cost.
2. Create a single-track production with `action: "save"`, no outgoing services, no webhook, one `wav-24bit` output and **automatic cuts off** (cuts break sync). Show the user the configuration.
3. With their OK: `auphonic_upload_file` the dry stem only, start once, `auphonic_wait_production` with the same UUID. Only `success: true` means done.
4. `auphonic_download_outputs` and use the verified `timeline_path` (aligned to the edit). A missing `timeline_path` is not a success.
5. `auphonic_check_timing` with the dry stem and the result: offsets above 10 ms fail.

### Local chain (no upload)

For clean rooms and as the fallback when no service is allowed:

```powershell
ffmpeg -i edit/mix/dialogue_raw.wav -af "highpass=f=80,afftdn=nr=10:nf=-50:tn=1,deesser=i=0.4,alimiter=limit=0.95" -c:a pcm_s24le edit/mix/dialogue_clean.wav
```
Add `bandreject=f=50:w=4` (and 100, 150 Hz) for mains hum; use 60 Hz in the Americas. Gentle settings only: the local denoiser smears speech if pushed.

## Check every repaired file

1. **Sync**: cross-correlate the repaired file against the dry stem at the start, middle and end. Trim the offset to 0 ms (±1 ms), and check the middle and end agree (no drift). The Auphonic route already did this through `timeline_path`.
2. **Length**: same duration as the dry stem to the sample, so the mix lines up with the picture.
3. **Artifacts** — Compare matched-level dry and processed excerpts of the same loud line, quiet line, sibilants, breath and soft ending. Listen for missing consonants, pumping and metallic tails. Record what was heard and flag any missing audio access. Preserve the dry original.
4. **Claims**: say what the chain actually did ("Auphonic, hum + noise reduction, −32 dB floor → −62 dB"). Loudness normalization is not noise removal.
5. Save as `edit/mix/dialogue.wav`, the voice input for `mix.py`. Music, room tone, screen sound and SFX stay separate stems.

Never splice repaired voice with raw camera audio in one sentence. If a version needs a line that was never repaired, repair it, or EQ- and level-match the raw piece to the repaired voice on a sentence both contain.
