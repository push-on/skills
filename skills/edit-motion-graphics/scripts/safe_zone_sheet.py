#!/usr/bin/env python3
"""Contact sheet of a vertical (or any) render with the safe zone drawn on each frame.

  python safe_zone_sheet.py render.mp4 sheet.jpg 0.5,2.6,5.6,12.2 [--zone 84,270,936,1290] [--band 1045,1430]

Default zone = graphics safe area for 1080x1920 Reels/TikTok/Shorts. --band draws the caption band too.
Needs ffmpeg, numpy, Pillow.
"""
import argparse
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video"); ap.add_argument("out"); ap.add_argument("times")
    ap.add_argument("--zone", default="84,270,936,1290")
    ap.add_argument("--band", help="y0,y1 of a caption band to draw as well")
    ap.add_argument("--cols", type=int, default=7)
    ap.add_argument("--scale", type=float, default=0.25)
    a = ap.parse_args()
    wh = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                         "-of", "csv=p=0", a.video], capture_output=True, text=True).stdout.strip().split(",")
    W, H = int(wh[0]), int(wh[1])
    z = [int(v) for v in a.zone.split(",")]
    try:
        font = ImageFont.load_default(60)
    except TypeError:
        font = ImageFont.load_default()
    tiles = []
    for t in [float(v) for v in a.times.split(",")]:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", a.video, "-frames:v", "1", "-f",
                              "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        im = Image.fromarray(np.frombuffer(raw, np.uint8).reshape(H, W, 3)).copy()
        d = ImageDraw.Draw(im)
        d.rectangle(z, outline=(0, 255, 120), width=5)
        if a.band:
            y0, y1 = (int(v) for v in a.band.split(","))
            d.rectangle([20, y0, W - 20, y1], outline=(255, 200, 0), width=3)
        d.text((20, H - 80), f"{t:.2f}s", fill=(255, 255, 0), font=font)
        tiles.append(im.resize((int(W * a.scale), int(H * a.scale))))
    tw, th = tiles[0].size
    rows = (len(tiles) + a.cols - 1) // a.cols
    sheet = Image.new("RGB", (min(len(tiles), a.cols) * tw, rows * th), (40, 40, 40))
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % a.cols) * tw, (i // a.cols) * th))
    sheet.save(a.out, quality=88)
    print(a.out)


if __name__ == "__main__":
    main()
