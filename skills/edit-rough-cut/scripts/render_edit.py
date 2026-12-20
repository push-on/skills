"""Render edl.json: per-segment zoom + grade, one crossfaded audio track, loudnorm.
Self-contained (ffmpeg + python only).

    python render_edit.py --edit-dir <dir>                      # 1080p draft -> <dir>/preview.mp4
    python render_edit.py --edit-dir <dir> --final -o <out.mp4> # source resolution

- picture: each range extracted by exact frame count, zoom crop anchored on `anchor`
  (that point keeps its screen position), grade, full->TV range, bt709 tags
- audio: ONE continuous track; 50ms handles + 100ms equal-power crossfade at every
  join (room tone never drops out); 3ms fades only at the very start/end
- loudness: two-pass loudnorm to -14 LUFS / -1 dBTP
"""
import argparse
import json
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

XFADE = 0.10


def run(cmd, capture=False, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                       stderr=subprocess.PIPE, text=True, errors="replace")
    if r.returncode:
        sys.exit(r.stderr[-1500:])
    return r


def probe(path):
    out = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
               "stream=width,height,avg_frame_rate", "-of", "json", path], capture=True).stdout
    s = json.loads(out)["streams"][0]
    return s["width"], s["height"], Fraction(s["avg_frame_rate"])


def zoom_filter(z, ax, ay):
    if z <= 1.0:
        return ""
    k = 1 - 1 / z
    return f"crop=w=iw/{z}:h=ih/{z}:x=iw*{ax}*{k:.6f}:y=ih*{ay}*{k:.6f}"


def review_size(width, height):
    scale = min(1920 / max(width, height), 1080 / min(width, height))
    return tuple(max(2, round(dim * scale / 2) * 2) for dim in (width, height))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--edit-dir", type=Path, default=Path.cwd())
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--overwrite", action="store_true", help="Replace an explicitly selected existing output")
    ap.add_argument("-o", "--output", type=Path)
    a = ap.parse_args()
    edit = a.edit_dir.resolve()
    out_path = (a.output or edit / ("final.mp4" if a.final else "preview.mp4")).resolve()
    if out_path.exists() and not (a.overwrite and a.output):
        ap.error("Output exists. Choose a new version with -o. Replacement requires -o and --overwrite.")
    edl = json.loads((edit / "edl.json").read_text(encoding="utf-8"))
    ranges, sources = edl["ranges"], edl["sources"]
    sources = {k: str((edit / path).resolve()) for k, path in sources.items()}
    if any(Path(path) == out_path or (out_path.exists() and out_path.samefile(path)) for path in sources.values()):
        ap.error("An output cannot replace a source")
    cache = edit / "cache"
    cache.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="render-", dir=cache) as scratch:
        render(a, edl, ranges, sources, Path(scratch), out_path)


def render(a, edl, ranges, sources, edit, out_path):

    sw, sh, rate = probe(sources[ranges[0]["source"]])
    w, h = (sw, sh) if a.final else review_size(sw, sh)
    preset, crf, tag = ("slow", "16", "final") if a.final else ("medium", "20", "draft")
    clips = edit / f"clips_{tag}"
    clips.mkdir(exist_ok=True)

    segs, durs = [], []
    for i, r in enumerate(ranges):
        nf = round((r["end"] - r["start"]) * rate)
        durs.append(float(nf / rate))
        vf = ",".join(p for p in (zoom_filter(r.get("zoom", 1.0), *r.get("anchor", [0.5, 0.5])),
                                  f"scale={w}:{h}:flags=lanczos", edl.get("grade", ""),
                                  "scale=out_range=tv", "format=yuv420p") if p)
        seg = clips / f"seg_{i:02d}.mp4"
        print(f"[{i:02d}] {r['source']} {r['start']:.2f} +{nf}fr x{r.get('zoom', 1.0):.1f}", flush=True)
        run(["ffmpeg", "-y", "-ss", f"{r['start']:.4f}", "-i", sources[r["source"]], "-frames:v", str(nf),
             "-vf", vf, "-an", "-c:v", "libx264", "-preset", preset, "-crf", crf, "-r", str(rate),
             "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
             str(seg)])
        segs.append(seg)

    lst = edit / "_concat.txt"
    lst.write_text("".join(f"file '{p.relative_to(edit).as_posix()}'\n" for p in segs), encoding="utf-8")
    video = edit / f"video_{tag}.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst.name, "-c", "copy", video.name], cwd=edit)
    lst.unlink()

    hd, names = XFADE / 2, list(sources)
    inputs = sum((["-i", sources[s]] for s in names), [])
    parts, n = [], len(ranges)
    for i, (r, d) in enumerate(zip(ranges, durs)):
        s0 = r["start"] - (hd if i else 0)
        s1 = r["start"] + d + (hd if i < n - 1 else 0)
        parts.append(f"[{names.index(r['source'])}:a]atrim={s0:.4f}:{s1:.4f},asetpts=PTS-STARTPTS,"
                     f"aformat=sample_rates=48000:channel_layouts=stereo[p{i}]")
    last = "p0"
    for i in range(1, n):
        parts.append(f"[{last}][p{i}]acrossfade=d={XFADE}:c1=qsin:c2=qsin[x{i}]")
        last = f"x{i}"
    total = sum(durs)
    parts.append(f"[{last}]afade=t=in:d=0.003,afade=t=out:st={total - 0.003:.4f}:d=0.003[out]")
    wav = edit / f"audio_{tag}.wav"
    run(["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(parts), "-map", "[out]", "-c:a", "pcm_s24le", str(wav)])
    samples = int(run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                       "stream=duration_ts", "-of", "csv=p=0", str(wav)], capture=True).stdout)
    if abs(samples - round(total * 48000)) > max(10, n * 6):
        sys.exit(f"Dialogue length mismatch ({samples} samples). Check cut handles before normalization.")

    meas = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(wav), "-af",
                "loudnorm=I=-14:TP=-1:LRA=11:print_format=json", "-f", "null", "-"], capture=True).stderr
    m = json.loads(meas[meas.rfind("{"):meas.rfind("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".mux-", dir=out_path.parent) as stage:
        candidate = Path(stage) / out_path.name
        run(["ffmpeg", "-y", "-i", str(video), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
             "-af", ln + f",aresample=48000,atrim=end_sample={samples},asetpts=N/SR/TB", "-ar", "48000", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(candidate)])
        streams = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(candidate)], capture=True).stdout)["streams"]
        durations = {s["codec_type"]: float(s["duration"]) for s in streams}
        if any(abs(durations.get(k, -1) - total) > max(1 / float(rate), .025) for k in ("video", "audio")):
            sys.exit(f"Expected {total:.5f}s, decoded stream durations {durations}. Check source handles and sample alignment.")
        if out_path.exists() and not a.overwrite:
            sys.exit("Output appeared during render. Choose another version.")
        candidate.replace(out_path)
    print(f"done: {out_path}  ({total:.2f}s, {w}x{h})")


if __name__ == "__main__":
    main()
