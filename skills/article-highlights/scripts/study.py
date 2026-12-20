"""Measure approved references locally. No uploads and no inference of fonts or channel identity."""

import json
import math
import shutil
import subprocess
from collections import Counter

from editor import need

W, H = 192, 108


def sample(path, at, region):
    x, y, w, h = region
    crop = f"crop=w=iw*{w:.8f}:h=ih*{h:.8f}:x=iw*{x:.8f}:y=ih*{y:.8f}:exact=1"
    cmd = ["ffmpeg", "-hide_banner", "-v", "error", "-nostdin"]
    if at:
        cmd += ["-ss", str(at)]
    cmd += [
        "-threads",
        "3",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-frames:v",
        "1",
        "-vf",
        f"{crop},scale={W}:{H}:flags=area,format=rgb24",
        "-f",
        "rawvideo",
        "pipe:1",
    ]
    pixels = subprocess.check_output(cmd)
    return pixels if len(pixels) == 3 * W * H else None


def analyze(data):
    # Average original samples per 4-bit bin. Quantized colors are observations, not brand tokens.
    sums = {}
    counts = Counter()
    for rgb in zip(data[::3], data[1::3], data[2::3]):
        key = tuple(v // 16 for v in rgb)
        counts[key] += 1
        if key not in sums:
            sums[key] = [0, 0, 0]
        a = sums[key]
        for i, n in enumerate(rgb):
            a[i] += n
    colors = []
    vivid = []
    for key, n in counts.most_common():
        rgb = tuple(round(x / n) for x in sums[key])
        if n < max(3, W * H * 0.0006):
            break
        item = {"hex": "#{:02X}{:02X}{:02X}".format(*rgb), "area_pct": round(100 * n / (W * H), 2)}
        if len(colors) < 6:
            colors.append(item)
        if len(vivid) < 4 and max(rgb) - min(rgb) > 64:
            vivid.append(item)
    return {"frequent": colors, "saturated_candidates": vivid}


def delta(a, b):
    if not b:
        return None
    diffs = [sum(abs(a[j + i] - b[j + i]) for i in range(3)) / 3 for j in range(0, len(a), 3)]
    return round(sum(v > 14 for v in diffs) * 100 / len(diffs), 2)


def run(opts):
    path = opts.reference.resolve()
    need(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Add ffmpeg and ffprobe to PATH.")
    need(path.is_file(), "Give a local reference file.")
    need(
        1 <= len(opts.at) <= 100 and all(t >= 0 and math.isfinite(t) for t in opts.at),
        "Choose 1–100 source times in seconds.",
    )
    need(not opts.out or not opts.out.exists(), "Choose a new JSON output path.")
    x, y, w, h = opts.region
    need(
        x >= 0 and y >= 0 and w > 0 and h > 0 and x + w <= 1.00000001 and y + h <= 1.00000001,
        "Crop must be a normalized in-frame rectangle.",
    )
    meta = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height,avg_frame_rate,nb_frames:format=duration",
                "-of",
                "json",
                str(path),
            ]
        )
    )
    need(meta.get("streams"), "No video track or still image.")
    stream = meta["streams"][0]
    need(w * stream["width"] >= 2 and h * stream["height"] >= 2, "Use a larger region.")
    duration = float(meta.get("format", {}).get("duration", 0))
    still = stream.get("nb_frames") == "1" or (
        not duration
        and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
    )
    observations = []
    for sec in opts.at:
        need(not still or sec == 0, "For a still set --at 0.")
        need(not duration or sec < duration, "A time exceeds the reference length.")
        raw = sample(path, sec, opts.region)
        need(raw, f"No frame at {sec} seconds.")
        follow = (
            sample(path, sec + 0.25, opts.region)
            if not still and (not duration or sec + 0.25 < duration)
            else None
        )
        observations.append(dict(at=sec, change_over_250ms_pct=delta(raw, follow), **analyze(raw)))
    report = {
        "reference": path.name,
        "region": opts.region,
        "stream": stream,
        "samples": observations,
        "interpretation": "Colors are estimated from a resized crop. Change is the area moving by >14 average RGB levels, and can include edits, subtitles or footage. Compare equivalent frames, inspect timing and verify fonts, marks and colors with the brand guide.",
    }
    out = json.dumps(report, indent=2, ensure_ascii=False)
    if opts.out:
        opts.out.parent.mkdir(parents=True, exist_ok=True)
        with opts.out.open("x", encoding="utf-8") as f:
            f.write(out + "\n")
    print(out)
