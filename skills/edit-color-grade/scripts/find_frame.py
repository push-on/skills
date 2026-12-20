#!/usr/bin/env python3
"""Find which raw camera frame a graded still (or reference image) came from.

  python find_frame.py still.png --raw "<folder with camera files>" [--region x0,y0,x1,y1]

Edge-pattern correlation (grading-independent): a coarse pass at 4 fps on every clip, then a frame-accurate pass
around the best hit. --region (fractions 0-1, e.g. 0.37,0.14,0.63,0.58 for face+hands) makes it robust when the
still and the take differ only in gesture. Score ~0.95+ = the same frame; ~0.8 = a similar shot (check other clips).
Needs ffmpeg, numpy, Pillow.
"""
import argparse
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

W, H = 320, 180
EXTS = {".mp4", ".mov", ".mxf", ".m4v", ".mkv"}


def edges(g):
    g = (g - g.mean()) / (g.std() + 1e-6)
    gx = np.diff(g, axis=1)[:-1]
    gy = np.diff(g, axis=0)[:, :-1]
    e = np.hypot(gx, gy)
    return (e - e.mean()) / (e.std() + 1e-6)


def frames(path, fps=None, ss=0.0, t=None):
    vf = (f"fps={fps}," if fps else "") + f"scale={W}:{H}:flags=area,format=gray"
    cmd = ["ffmpeg", "-v", "error", "-ss", str(ss)] + (["-t", str(t)] if t else []) + ["-i", str(path), "-vf", vf,
                                                                                         "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(float)


def rate(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout.strip()
    a, b = (r.split("/") + ["1"])[:2]
    return float(a) / float(b)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("still")
    ap.add_argument("--raw", required=True, help="folder (searched recursively) or a single video file")
    ap.add_argument("--region", help="x0,y0,x1,y1 as 0-1 fractions to compare only part of the frame")
    a = ap.parse_args()
    reg = [float(v) for v in a.region.split(",")] if a.region else [0, 0, 1, 1]
    x0, y0, x1, y1 = int(reg[0] * W), int(reg[1] * H), int(reg[2] * W), int(reg[3] * H)
    crop = lambda f: f[y0:y1, x0:x1]
    ref = edges(crop(np.asarray(Image.open(a.still).convert("L").resize((W, H), Image.BILINEAR), float)))
    p = Path(a.raw)
    clips = [p] if p.is_file() else sorted(q for q in p.rglob("*") if q.suffix.lower() in EXTS)
    best = []
    for c in clips:
        fr = frames(c, 4)
        if not len(fr):
            continue
        sc = [float((edges(crop(f)) * ref).mean()) for f in fr]
        i = int(np.argmax(sc))
        best.append((sc[i], c, i / 4))
        print(f"{c.name:40s} coarse best {sc[i]:.3f} at {i / 4:.2f}s")
    if not best:
        raise SystemExit("no video files found")
    s, c, t0 = max(best)
    r = rate(c)
    ss = max(0.0, t0 - 0.5)
    fr = frames(c, None, ss, 1.0)
    sc = [float((edges(crop(f)) * ref).mean()) for f in fr]
    i = int(np.argmax(sc))
    print(f"BEST {c} t={ss + i / r:.3f} score={sc[i]:.3f}")


if __name__ == "__main__":
    main()
