"""Audio level (dBFS, 10ms RMS) at every cut edge of edl.json, plus each source's
noise floor. A good edge sits at room tone (near the floor), not mid-speech.

    python analyze_cuts.py --edit-dir <dir>
"""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np

SR = 48000
ap = argparse.ArgumentParser()
ap.add_argument("--edit-dir", type=Path, default=Path.cwd())
edit = ap.parse_args().edit_dir.resolve()
edl = json.loads((edit / "edl.json").read_text(encoding="utf-8"))
cache = {}


def audio(src):
    if src not in cache:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", edl["sources"][src], "-vn", "-ac", "1",
                              "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
        cache[src] = np.frombuffer(raw, np.float32)
    return cache[src]


def db(a, t, w=0.01):
    s = a[int(t * SR):int((t + w) * SR)]
    return 20 * np.log10(np.sqrt(np.mean(s ** 2)) + 1e-9) if len(s) else -120.0


floors = {}
for src in edl["sources"]:
    a = audio(src)
    floors[src] = np.percentile([db(a, t) for t in np.arange(0, len(a) / SR - 0.01, 0.01)], 10)
    print(f"{src}: noise floor {floors[src]:.1f} dB")

for i, r in enumerate(edl["ranges"]):
    a, f = audio(r["source"]), floors[r["source"]]
    head, tail = db(a, r["start"], 0.03), db(a, r["end"] - 0.03, 0.03)
    flag = lambda x: "ok" if x < f + 12 else "MID-SPEECH"
    print(f"[{i:02d}] {r['source']} head {head:6.1f} {flag(head):10} tail {tail:6.1f} {flag(tail)}")
