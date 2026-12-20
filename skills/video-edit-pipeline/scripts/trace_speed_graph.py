#!/usr/bin/env python3
"""Turn an After Effects speed-graph screenshot into an exact GSAP CustomEase.

  python trace_speed_graph.py graph.png --keys 22,468 --baseline 366 [--top 70] [--skip-x 62] [--name aeCrash]

--keys     x pixel of the first and last keyframe (the small squares on the baseline)
--baseline y pixel of zero speed (the keyframe squares' row)
--top      y pixel above which to ignore (the graph's top edge / labels)
--skip-x   ignore curve pixels left of this x (where axis labels overlap the curve; they're interpolated)
The curve is the light-grey line. Speed is integrated into progress, normalised 0-1 and printed as a CustomEase
path, plus where its peak speed falls (frame of N) so you can put the peak on the sound hit. Duration: count the
frames between the keys on the graph's ruler (e.g. 40 f at 30 fps = 1.333 s) and keep it.
Needs numpy and Pillow.
"""
import argparse

import numpy as np
from PIL import Image


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image")
    ap.add_argument("--keys", required=True)
    ap.add_argument("--baseline", type=int, required=True)
    ap.add_argument("--top", type=int, default=40)
    ap.add_argument("--skip-x", type=int, default=0)
    ap.add_argument("--frames", type=int, default=40, help="frames between the keys (for the report)")
    ap.add_argument("--name", default="aeCurve")
    ap.add_argument("--points", type=int, default=90)
    a = ap.parse_args()
    x0, x1 = (int(v) for v in a.keys.split(","))
    img = np.asarray(Image.open(a.image).convert("RGB")).astype(int)
    grey = (img[..., 0] > 150) & (abs(img[..., 0] - img[..., 1]) < 14) & (abs(img[..., 1] - img[..., 2]) < 14)
    xs = np.arange(x0, x1 + 1)
    sp = np.full(len(xs), np.nan)
    for k, x in enumerate(xs):
        ys = np.where(grey[a.top:a.baseline - 2, x])[0]
        if len(ys) and x >= a.skip_x:
            sp[k] = a.baseline - (a.top + ys.min())
    sp[0] = sp[-1] = 0
    ok = ~np.isnan(sp)
    sp = np.interp(xs, xs[ok], sp[ok])
    t = (xs - x0) / (x1 - x0)
    p = np.concatenate([[0], np.cumsum((sp[1:] + sp[:-1]) / 2)])
    p /= p[-1]
    k = int(np.argmax(sp))
    print(f"peak speed at frame {t[k] * a.frames:.1f} of {a.frames}; peak/avg {sp.max() / sp.mean():.2f}; "
          f"half the move done by frame {np.interp(0.5, p, t) * a.frames:.1f}")
    idx = np.linspace(0, len(t) - 1, a.points).astype(int)[1:]
    path = "M0,0 " + " ".join(f"L{t[j]:.4f},{p[j]:.4f}" for j in idx)
    print(f'CustomEase.create("{a.name}", "{path}");')


if __name__ == "__main__":
    main()
