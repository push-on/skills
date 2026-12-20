"""Beat plan -> edl.json for a talking-head rough cut.

    python build_edl.py --edit-dir <dir>          (reads <dir>/plan.json)

plan.json:
{
  "sources": {"C0001": "D:/abs/path/C0001.MP4", ...},
  "beats": [["C0001", first_word_start, last_word_start, "HOOK", "note"], ...],
  "grade": "<ffmpeg filter or empty>",
  "zoom": 1.2,                 # punch-in on every other segment (1.0 = off)
  "anchor": [0.53, 0.30],      # eye-line point (fraction of frame) the zoom is anchored on
  "keep_pause": 0.3,           # pause length left where a pause is cut (breathing space)
  "noise": "-32dB"             # silencedetect threshold (check against the noise floor)
}
Transcripts: <dir>/transcripts/<source>.json in video-use format (word-level).

Steps: beat words -> pad (80ms in / 120ms out, never into a cut neighbour) ->
split internal pauses (only if >= 0.3s is saved, leaving keep_pause) ->
merge near-contiguous pieces -> snap each edge to the quietest 30ms point within
+/-150ms of real audio -> align to the frame grid -> alternate wide / punch-in.
"""
import argparse
import json
import re
import subprocess
from fractions import Fraction
from pathlib import Path

import numpy as np

PAD_IN, PAD_OUT = 0.08, 0.12
WORD_GAP = 0.35      # transcript gap that starts a new word group
MIN_SAVE = 0.3       # only cut a pause if this much time is saved
SNAP_WIN = 0.15
SR = 48000

ap = argparse.ArgumentParser()
ap.add_argument("--edit-dir", type=Path, default=Path.cwd())
args = ap.parse_args()
EDIT = args.edit_dir.resolve()
plan = json.loads((EDIT / "plan.json").read_text(encoding="utf-8"))
SOURCES = plan["sources"]
KEEP = float(plan.get("keep_pause", 0.3))
NOISE = plan.get("noise", "-32dB")


def fps_of(src):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=avg_frame_rate", "-of", "csv=p=0", SOURCES[src]],
                         capture_output=True, text=True).stdout.strip()
    return float(Fraction(out)) if out and out != "0/0" else 24.0


def silences(src):
    cache = EDIT / "transcripts" / f"{src}.silences.{NOISE}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", SOURCES[src], "-vn",
                          "-af", f"silencedetect=noise={NOISE}:d=0.2", "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    pairs = list(zip([float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)],
                     [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]))
    cache.write_text(json.dumps(pairs))
    return pairs


def refine(src, start, end):
    """Trim silent head/tail; cut internal pauses that save >= MIN_SAVE, leaving KEEP."""
    pieces, cur = [], start
    for s, e in silences(src):
        if e <= cur or s >= end:
            continue
        if s <= cur:
            cur = max(cur, e - PAD_IN)
        elif e >= end:
            end = min(end, s + PAD_OUT)
        elif (e - s) - KEEP >= MIN_SAVE:
            pieces.append((cur, s + KEEP * 0.6))
            cur = e - KEEP * 0.4
    pieces.append((cur, end))
    return [(a, b) for a, b in pieces if b - a > 0.2]


_words, _aud = {}, {}


def words(src):
    if src not in _words:
        t = json.loads((EDIT / "transcripts" / f"{src}.json").read_text(encoding="utf-8"))
        _words[src] = [w for w in t["words"] if w["type"] == "word"]
    return _words[src]


def audio(src):
    if src not in _aud:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SOURCES[src], "-vn", "-ac", "1", "-ar", str(SR),
                              "-f", "f32le", "-"], capture_output=True).stdout
        _aud[src] = np.frombuffer(raw, np.float32)
    return _aud[src]


def quietest(src, t, lo, hi):
    a, best, best_t = audio(src), 1e9, t
    for c in np.arange(lo, hi, 0.005):
        s = a[int((c - 0.015) * SR):int((c + 0.015) * SR)]
        if len(s):
            e = float(np.mean(s ** 2)) + 1e-4 * (c - t) ** 2
            if e < best:
                best, best_t = e, c
    return best_t


ranges = []
for src, a, b, beat, note in plan["beats"]:
    ws = [w for w in words(src) if a - 0.005 <= w["start"] <= b + 0.005]
    assert ws, f"no words in {src} {a}-{b}"
    groups, cur = [], [ws[0]]
    for w in ws[1:]:
        if w["start"] - cur[-1]["end"] > WORD_GAP:
            groups.append(cur); cur = [w]
        else:
            cur.append(w)
    groups.append(cur)
    allw = words(src)
    for g in groups:
        i0, i1 = allw.index(g[0]), allw.index(g[-1])
        prev_end = allw[i0 - 1]["end"] if i0 > 0 else 0.0
        next_start = allw[i1 + 1]["start"] if i1 + 1 < len(allw) else 1e9
        a0 = max(0.0, min(prev_end, g[0]["start"]), g[0]["start"] - PAD_IN)
        b0 = min(max(next_start, g[-1]["end"]), g[-1]["end"] + PAD_OUT)
        for a1, b1 in refine(src, a0, b0):
            ranges.append({"source": src, "start": a1, "end": b1, "beat": beat, "reason": note,
                           "quote": " ".join(w["text"] for w in g if w["end"] > a1 and w["start"] < b1)})

merged = []
for r in ranges:
    m = merged[-1] if merged else None
    if m and m["source"] == r["source"] and 0 <= r["start"] - m["end"] < MIN_SAVE:
        m["end"] = r["end"]; m["quote"] += " " + r["quote"]
        if r["beat"] not in m["beat"].split("+"):
            m["beat"] += "+" + r["beat"]
    else:
        merged.append(dict(r))
ranges = merged

for r in ranges:
    fps = fps_of(r["source"])
    s, e = r["start"], r["end"]
    s = quietest(r["source"], s, s - SNAP_WIN, min(s + SNAP_WIN, e - 0.3))
    e = quietest(r["source"], e, max(e - SNAP_WIN, s + 0.3), e + SNAP_WIN)
    r["start"], r["end"] = round(round(s * fps) / fps, 4), round(round(e * fps) / fps, 4)

zoom, anchor = float(plan.get("zoom", 1.2)), list(plan.get("anchor", [0.5, 0.33]))
for i, r in enumerate(ranges):
    r["zoom"] = 1.0 if i % 2 == 0 else zoom
    r["anchor"] = anchor

total = sum(r["end"] - r["start"] for r in ranges)
edl = {"version": 1, "sources": {s: SOURCES[s] for s in sorted({r["source"] for r in ranges})},
       "ranges": ranges, "grade": plan.get("grade", ""), "overlays": [], "total_duration_s": round(total, 2)}
(EDIT / "edl.json").write_text(json.dumps(edl, ensure_ascii=False, indent=2), encoding="utf-8")
for r in ranges:
    print(f'{r["source"]} {r["start"]:8.2f}-{r["end"]:8.2f} ({r["end"]-r["start"]:5.2f}) x{r["zoom"]:.1f} {r["beat"]}')
print(f"{len(ranges)} segments, {total:.1f}s")
