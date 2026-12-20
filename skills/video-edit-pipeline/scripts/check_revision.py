"""Screen locked, equal-length CFR revisions for unexpected changes. No files written."""
import argparse
import json
import math
import subprocess
from fractions import Fraction
from contextlib import contextmanager
import numpy as np


def probe(path):
    data = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", path]))
    streams = data["streams"]
    v = next(s for s in streams if s["codec_type"] == "video")
    a = next(s for s in streams if s["codec_type"] == "audio")
    return (v["width"], v["height"], Fraction(v["avg_frame_rate"]),
            a["channels"], a["sample_rate"], float(v.get("start_time", 0)),
            float(a.get("start_time", 0)))


@contextmanager
def pipe(path, args):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", path] + args + ["pipe:1"]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as p:
        try:
            yield p.stdout
            if p.wait():
                raise ValueError("Decoder failed")
        finally:
            p.stdout.close()
            if p.poll() is None:
                p.kill()


def scan(paths, audio, fps, windows, limit, channels):
    args = (["-map", "0:a:0", "-ar", "8000", "-f", "s16le"] if audio else
            ["-map", "0:v:0", "-vf", "scale=192:108:flags=area,format=rgb24",
             "-fps_mode", "passthrough", "-f", "rawvideo"])
    size = 320 * channels if audio else 192 * 108 * 3
    rate = 50 if audio else fps
    count = checked = flagged = 0
    peak = 0
    samples = []
    with pipe(paths[0], args) as a, pipe(paths[1], args) as b:
        while True:
            x, y = a.read(size), b.read(size)
            if len(x) != len(y):
                raise ValueError("Different decoded lengths")
            if not x:
                break
            if not audio and len(x) != size:
                raise ValueError("Incomplete frame")
            start = count / rate
            count += 1
            if any(lo < count / rate and start < hi for lo, hi in windows):
                continue
            checked += 1
            if x == y:
                continue
            dt = "<i2" if audio else "u1"
            diff = np.frombuffer(x, dt).astype(np.float32) - np.frombuffer(y, dt)
            if audio:
                score = float(np.sqrt(np.mean(diff * diff))) / 32768
            else:
                tiles = np.abs(diff).reshape(9, 12, 16, 12, 3)
                score = float(tiles.mean(axis=(1, 3, 4)).max())
            peak = max(peak, score)
            if score > limit:
                flagged += 1
                if len(samples) < 12:
                    samples.append(round(start, 4))
    if not checked:
        raise ValueError("No protected content to compare")
    return dict(total=count, checked=checked, flagged=flagged, first_seconds=samples,
                peak=round(peak, 6), threshold=limit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--allow", action="append", default=[], metavar="START:END",
                        help="Permitted change in decimal seconds, repeatable")
    parser.add_argument("--rgb", type=float, default=6, help="Max tile mean RGB error")
    parser.add_argument("--pcm", type=float, default=0.012, help="20 ms RMS error in full scale")
    args = parser.parse_args()
    try:
        paths = [args.before, args.after]
        meta = probe(paths[0])
        if meta != probe(paths[1]) or meta[2] <= 0:
            raise ValueError("Stream layout, start time or frame rate changed")
        if not all(math.isfinite(k) and k >= 0 for k in [args.rgb, args.pcm]):
            raise ValueError("Invalid threshold")
        windows = []
        for pair in args.allow:
            lo, hi = map(float, pair.split(":"))
            if not (0 <= lo < hi < math.inf):
                raise ValueError("Invalid window")
            windows.append((lo, hi))
        video = scan(paths, False, float(meta[2]), windows, args.rgb, meta[3])
        if any(hi > video["total"] / float(meta[2]) + 0.00001 for lo, hi in windows):
            raise ValueError("Window exceeds runtime")
        audio = scan(paths, True, float(meta[2]), windows, args.pcm, meta[3])
        print(json.dumps(dict(video=video, audio=audio, allowed=windows), indent=2))
        return int(bool(video["flagged"] or audio["flagged"]))
    except (ValueError, KeyError, StopIteration, subprocess.SubprocessError,
            OSError, ZeroDivisionError) as e:
        parser.error("Comparison failed. Check both input streams. " + str(e))


if __name__ == "__main__":
    raise SystemExit(main())

