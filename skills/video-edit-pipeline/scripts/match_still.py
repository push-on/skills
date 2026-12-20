#!/usr/bin/env python3
"""Fit a 3D LUT that reproduces a graded still from its raw (log) camera frame.

  pass 1: python match_still.py still.png CLIP.MP4 19.728 --base grade_current.cube -o m1.cube      (no --outlier!)
  pass 2: ... --base m1.cube -o m2.cube --outlier 0.10
  pass 3: ... --base m2.cube -o grade_match.cube --outlier 0.10 --grid 65 --sigma 1.2 --skin-weight 8 --compare cmp.jpg
  Tested: 27 -> 4.1 -> 3.3 -> 2.8 levels mean error on a Sony S-Log3 frame vs a Premiere-graded still.

1. decodes the raw frame the way the grade render does (full range, float RGB code values)
2. aligns the still (phase correlation, integer shift)
3. residual = still - base_LUT(raw) on smooth pixels, binned on a grid of raw code values (count weighted),
   Gaussian-smoothed in 3D, faded to a wide average where there are few samples, added to the base LUT
4. writes a 65^3 .cube and prints per-patch errors in 8-bit levels (~2.5 mean = visually exact)
Find the clip and time with find_frame.py first. Needs ffmpeg, numpy, scipy, Pillow.
"""
import argparse
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

W, H = 1920, 1080


def raw_frame(path, t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(path), "-frames:v", "1", "-vf",
                        f"scale={W}:{H}:in_range=pc:out_range=pc:flags=area,format=gbrpf32le", "-f", "rawvideo", "-"],
                       capture_output=True).stdout
    p = np.frombuffer(r, np.float32).reshape(3, H, W)  # planes g, b, r
    return np.stack([p[2], p[0], p[1]], -1)


def read_cube(path):
    rows = [l.split() for l in Path(path).read_text().splitlines()]
    vals = [r for r in rows if len(r) == 3 and r[0][0] in "0123456789-."]
    n = round(len(vals) ** (1 / 3))
    return np.array(vals, np.float32).reshape(n, n, n, 3)  # [b][g][r]


def identity_cube(n=65):
    g = np.linspace(0, 1, n, dtype=np.float32)
    b, gg, r = np.meshgrid(g, g, g, indexing="ij")
    return np.stack([r, gg, b], -1)


def apply_cube(cube, rgb):
    n = cube.shape[0]
    c = np.clip(rgb, 0, 1) * (n - 1)
    co = [c[..., 2].ravel(), c[..., 1].ravel(), c[..., 0].ravel()]
    return np.stack([map_coordinates(cube[..., k], co, order=1, mode="nearest") for k in range(3)], -1).reshape(rgb.shape)


def write_cube(path, cube, title):
    with open(path, "w", encoding="utf-8") as f:
        f.write(f'TITLE "{title}"\nLUT_3D_SIZE {cube.shape[0]}\nDOMAIN_MIN 0.0 0.0 0.0\nDOMAIN_MAX 1.0 1.0 1.0\n')
        for v in cube.reshape(-1, 3):
            f.write(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("still"); ap.add_argument("clip"); ap.add_argument("time", type=float)
    ap.add_argument("--base", help="starting LUT (default: identity; a log->709 base fits much better)")
    ap.add_argument("-o", "--out", default="grade_match.cube")
    ap.add_argument("--grid", type=int, default=33, help="fit grid (33 first passes, 65 for refinement)")
    ap.add_argument("--sigma", type=float, default=1.0, help="3D smoothing in grid cells")
    ap.add_argument("--outlier", type=float, default=1.0, help="drop pixels already off by more than this (0-1)")
    ap.add_argument("--skin-weight", type=int, default=0, help="repeat pixels in --skin-box this many times")
    ap.add_argument("--skin-box", default="0.42,0.21,0.58,0.65", help="x0,y0,x1,y1 fractions of face/hands")
    ap.add_argument("--compare", help="save a still|ours side-by-side JPG here")
    a = ap.parse_args()

    tgt = np.asarray(Image.open(a.still).convert("RGB").resize((W, H), Image.LANCZOS), np.float32) / 255
    raw = raw_frame(a.clip, a.time)
    lum = lambda x: x.mean(-1)
    A = np.fft.fft2(lum(raw) - lum(raw).mean()); B = np.fft.fft2(lum(tgt) - lum(tgt).mean())
    xc = np.fft.ifft2(A * np.conj(B) / (np.abs(A * np.conj(B)) + 1e-9)).real
    dy, dx = np.unravel_index(np.argmax(xc), xc.shape)
    dy = dy - H if dy > H // 2 else dy; dx = dx - W if dx > W // 2 else dx
    print(f"shift raw vs still: {dy},{dx}  peak {xc.max():.3f} (shift should be ~0,0; a large shift means another frame, run find_frame.py)")
    tgt = np.roll(tgt, (dy, dx), (0, 1))

    base = read_cube(a.base) if a.base else identity_cube()
    pred = apply_cube(base, raw)
    m = np.zeros((H, W), bool); m[40:-40, 60:-60] = True
    gy, gx = np.gradient(lum(tgt)); m &= np.hypot(gx, gy) < 0.03          # smooth areas only
    x = raw[m]; res = (tgt - pred)[m]
    if a.skin_weight:
        f = [float(v) for v in a.skin_box.split(",")]
        sk = np.zeros_like(m); sk[int(f[1] * H):int(f[3] * H), int(f[0] * W):int(f[2] * W)] = True; sk &= m
        x = np.concatenate([x] + [raw[sk]] * a.skin_weight); res = np.concatenate([res] + [(tgt - pred)[sk]] * a.skin_weight)
    keep = np.abs(res).max(1) < a.outlier
    x, res = x[keep], res[keep]
    print(f"fit pixels {len(x)}  kept {keep.mean() * 100:.1f}%")

    N = a.grid
    idx = np.clip(np.round(x * (N - 1)).astype(int), 0, N - 1)
    fi = idx[:, 2] * N * N + idx[:, 1] * N + idx[:, 0]
    cnt = np.bincount(fi, minlength=N ** 3).astype(np.float64).reshape(N, N, N)
    acc = np.stack([np.bincount(fi, res[:, k], minlength=N ** 3) for k in range(3)], -1).reshape(N, N, N, 3)
    cs = gaussian_filter(cnt, a.sigma)
    corr = np.stack([gaussian_filter(acc[..., k], a.sigma) for k in range(3)], -1) / np.maximum(cs, 1e-9)[..., None]
    conf = (cs / (cs + 1.5))[..., None]
    wc = gaussian_filter(cnt, 5.0)
    wide = np.stack([gaussian_filter(acc[..., k], 5.0) for k in range(3)], -1) / np.maximum(wc, 1e-9)[..., None]
    wide *= (wc / (wc + 2.0))[..., None]
    corr = corr * conf + (1 - conf) * wide

    n = base.shape[0]
    gi = np.linspace(0, N - 1, n)
    bb, gg, rr = np.meshgrid(gi, gi, gi, indexing="ij")
    up = np.stack([map_coordinates(corr[..., k], [bb.ravel(), gg.ravel(), rr.ravel()], order=1).reshape(n, n, n)
                   for k in range(3)], -1)
    out = np.clip(base + up, 0, 1).astype(np.float32)
    write_cube(a.out, out, "match_still")

    after = apply_cube(out, raw)
    print(f"mean |err| smooth areas: before {np.abs(tgt - pred)[m].mean() * 255:.2f} -> after "
          f"{np.abs(tgt - after)[m].mean() * 255:.2f} levels; whole frame {np.abs(tgt - after)[40:-40, 60:-60].mean() * 255:.2f}")
    if a.compare:
        Image.fromarray((np.concatenate([tgt, after], 1)[::2, ::2] * 255).clip(0, 255).astype(np.uint8)).save(a.compare, quality=92)
    print(a.out)


if __name__ == "__main__":
    main()
