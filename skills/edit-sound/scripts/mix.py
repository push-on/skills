#!/usr/bin/env python3
"""Final sound: voice + ducked music + SFX spotted to the picture -> -14 LUFS master, muxed onto the video.

  python mix.py --video picture.mp4 --voice dialogue.wav --music track.wav --cues cues.txt -o final.mp4
       [--voice-delay 0] [--music-delay 0] [--music-lufs -23] [--sfx-root <SFX folder>] [--end-lift 36.95]

cues.txt, one per line (# comments allowed):   <file>  <time s>  <peak|start|end>  <peak dBFS>
  peak  = the loudest point lands on the time (impacts, whooshes)
  start = the sound starts there (shines, clicks, foley)
  end   = the sound ends there (risers into a hit)
Music: levelled to --music-lufs-ish RMS, then an STFT dynamic EQ driven by the voice: -8 dB broadband and a
further -6 dB in 250 Hz-4 kHz while speech is active (60 ms attack, 350 ms release). No ducking after --end-lift
(music lifts +3.5 dB into the end card); 1.3 s fade at the end. SFX duck -3 dB under speech.
Master: limiter 0.85 -> two-pass loudnorm -14 LUFS / -1 dBTP -> AAC 256k 48 kHz, video stream copied.
Needs ffmpeg and numpy.
"""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np

SR = 48000


def run(cmd, **kw):
    return subprocess.run([str(c) for c in cmd], check=True, capture_output=True, **kw)


def load(path, ch=2):
    raw = run(["ffmpeg", "-v", "error", "-i", path, "-ac", ch, "-ar", SR, "-f", "f32le", "-"]).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch).copy()


def save(path, a):
    run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", SR, "-ac", a.shape[1], "-i", "-", "-c:a", "pcm_f32le",
         path], input=a.astype(np.float32).tobytes())


def env(a, win=0.02):
    m = np.abs(a).max(1)
    k = max(1, int(win * SR))
    return np.convolve(m, np.ones(k) / k, mode="same")


def follow(x, attack, release):
    y = np.empty_like(x); v = 0.0
    for i, s in enumerate(x):
        v += (s - v) * (attack if s > v else release); y[i] = v
    return y


def duck(music, speech, hop=512, n=2048):
    win = np.hanning(n).astype(np.float32)
    frames = max(0, (len(music) - n) // hop + 1)
    f = np.fft.rfftfreq(n, 1 / SR)
    band = np.convolve(((f > 250) & (f < 4000)).astype(np.float32), np.hanning(9) / np.hanning(9).sum(), "same")
    act = np.array([speech[i * hop + n // 2] for i in range(frames)])
    fs = hop / SR
    act = follow(act, 1 - np.exp(-fs / 0.06), 1 - np.exp(-fs / 0.35))
    out = np.zeros_like(music); norm = np.zeros(len(music), np.float32)
    for ch in range(music.shape[1]):
        x = music[:, ch]
        for i in range(frames):
            s = i * hop
            X = np.fft.rfft(x[s:s + n] * win) * 10 ** ((-8 * act[i] - 6 * act[i] * band) / 20)
            out[s:s + n, ch] += np.fft.irfft(X, n).astype(np.float32) * win
            if ch == 0:
                norm[s:s + n] += win ** 2
    return out / np.maximum(norm, 1e-6)[:, None]


def loudnorm(path):
    s = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af",
                        "alimiter=limit=0.85:level=false,loudnorm=I=-14:TP=-1:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return json.loads(s[s.rfind("{"):s.rfind("}") + 1])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--video", required=True); ap.add_argument("--voice", required=True)
    ap.add_argument("--music"); ap.add_argument("--cues"); ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--voice-delay", type=float, default=0.0, help="seconds; negative trims the head")
    ap.add_argument("--music-delay", type=float, default=0.0)
    ap.add_argument("--music-lufs", type=float, default=-23.0)
    ap.add_argument("--sfx-root", default=".")
    ap.add_argument("--end-lift", type=float, help="time where ducking stops and the music lifts into the end card")
    a = ap.parse_args()

    total = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.video],
                      text=True).stdout)
    N = int(round(total * SR))
    vocal = np.zeros((N, 2), np.float32)
    v = load(a.voice)
    d = int(round(a.voice_delay * SR))
    if d >= 0:
        k = min(len(v), N - d); vocal[d:d + k] = v[:k]
    else:
        v = v[-d:]; k = min(len(v), N); vocal[:k] = v[:k]
    speech = np.clip((env(vocal, 0.03) - 0.015) / 0.05, 0, 1)
    t = np.arange(N) / SR
    lift = np.clip((t - a.end_lift) / 0.3, 0, 1) if a.end_lift else np.zeros(N)
    speech *= 1 - lift

    music = np.zeros((N, 2), np.float32)
    if a.music:
        m = load(a.music); md = int(a.music_delay * SR)
        k = min(N - md, len(m)); music[md:md + k] = m[:k]
        rms = np.sqrt(np.mean(music[int(1 * SR):max(int(1 * SR) + 1, N - int(2 * SR))] ** 2) + 1e-12)
        music *= 10 ** (a.music_lufs / 20) / rms
        music = duck(music, speech)
        music *= (1 + 0.5 * lift)[:, None]
        fo = int(1.3 * SR); music[N - fo:] *= (np.linspace(1, 0, fo) ** 2)[:, None]

    sfx = np.zeros((N, 2), np.float32)
    if a.cues:
        for line in Path(a.cues).read_text(encoding="utf-8-sig").splitlines():
            line = line.split("#")[0].strip()
            if not line:
                continue
            *name, tt, mode, pk = line.split()
            f = Path(a.sfx_root) / " ".join(name)
            if not f.exists():
                raise SystemExit(f"SFX not found: {f}")
            s = load(f); e = env(s, 0.01)
            ref = {"peak": int(np.argmax(e)), "start": int(np.argmax(e > e.max() * 0.05)), "end": len(s)}[mode]
            s = s * (10 ** (float(pk) / 20) / (np.abs(s).max() + 1e-9))
            p0 = int(float(tt) * SR) - ref; a0, b0 = max(p0, 0), min(p0 + len(s), N)
            if a0 < b0:
                sfx[a0:b0] += s[a0 - p0:b0 - p0]
        sfx *= (10 ** (-3 * speech / 20))[:, None]

    out = Path(a.out)
    pre = out.with_suffix(".mix_pre.wav")
    save(pre, vocal + music + sfx)
    m1 = loudnorm(pre)
    ln = (f"loudnorm=I=-14:TP=-1:LRA=11:measured_I={m1['input_i']}:measured_TP={m1['input_tp']}:"
          f"measured_LRA={m1['input_lra']}:measured_thresh={m1['input_thresh']}:offset={m1['target_offset']}:linear=true")
    run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-i", pre, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-af", f"alimiter=limit=0.85:level=false,{ln}", "-ar", SR, "-c:a", "aac", "-b:a", "256k", "-shortest",
         "-movflags", "+faststart", out])
    s = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(out), "-af", "loudnorm=print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    m2 = json.loads(s[s.rfind("{"):s.rfind("}") + 1])
    print(f"done: {out}  I={m2['input_i']} LUFS  TP={m2['input_tp']} dBTP")


if __name__ == "__main__":
    main()
