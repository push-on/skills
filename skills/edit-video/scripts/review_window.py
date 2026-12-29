"""Extract a private, time-indexed listening and picture sample using local FFmpeg.
Does no uploading, rendering of the edit, quality scoring or sign-off.
"""
import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import wave


def number(x):
    v = float(x)
    if not math.isfinite(v) or v < 0:
        raise argparse.ArgumentTypeError("Use a finite, nonnegative value")
    return v


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("media", type=Path)
    ap.add_argument("output", type=Path, help="New private folder, never overwritten")
    ap.add_argument("--start", type=number, required=True, help="Seconds from program start")
    ap.add_argument("--duration", type=number, required=True, help="Length in seconds")
    ap.add_argument("--fps", type=number, default=3, help="Approximate sample rate, 0 for every decoded frame")
    ap.add_argument("--edge", type=int, default=720, help="Maximum long side, 0 keeps native resolution")
    ap.add_argument("--audio-only", action="store_true")
    ap.add_argument("--video-only", action="store_true")
    ap.add_argument("--track", type=int, default=0, help="Zero-based audio stream number")
    args = ap.parse_args()
    if not args.duration or args.edge < 0 or args.track < 0 or (args.audio_only and args.video_only):
        ap.error("Choose a positive duration and compatible stream options")
    src = args.media.resolve(strict=True)
    if not src.is_file():
        ap.error("Expected a local file")
    out = args.output.resolve()
    if out.exists():
        ap.error("Choose an unused output directory")
    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(src)]))
    tracks = probe["streams"]
    vid = [s for s in tracks if s["codec_type"] == "video" and not s["disposition"].get("attached_pic")]
    aud = [s for s in tracks if s["codec_type"] == "audio"]
    if (args.audio_only or args.track) and args.track >= len(aud):
        ap.error("Selected audio stream is absent")
    if args.video_only and not vid:
        ap.error("No moving video stream")
    use_a = bool(aud) and not args.video_only
    use_v = bool(vid) and not args.audio_only
    if not (use_a or use_v):
        ap.error("No requested streams")
    length = probe.get("format", {}).get("duration")
    if length and args.start >= float(length):
        ap.error("Window starts beyond the source")
    out.mkdir(parents=True, exist_ok=False)
    cmd = ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-n", "-xerror",
           "-ss", str(args.start), "-t", str(args.duration), "-i", str(src)]
    if use_v:
        filters = []
        if args.fps:
            filters.append(f"select='isnan(prev_selected_t)+gte(t-prev_selected_t,{1/args.fps:.10f}-0.00001)'")
        if args.edge:
            filters.append(f"scale='min(iw,{args.edge})':'min(ih,{args.edge})':force_original_aspect_ratio=decrease")
        filters.append("showinfo=checksum=0")
        cmd += ["-map", "0:"+str(vid[0]["index"]), "-an", "-vf", ",".join(filters),
                "-fps_mode", "passthrough", str(out/"frame-%06d.png")]
    if use_a:
        cmd += ["-map", "0:a:"+str(args.track), "-vn", "-af", "aresample=24000:first_pts=0",
                "-ac", "1", "-c:a", "pcm_s16le", str(out/"listen.wav")]
    result = subprocess.run(cmd, stderr=subprocess.PIPE, text=True, errors="replace")
    if result.returncode:
        raise RuntimeError(result.stderr[-1600:])
    meta = dict(source=str(src), source_bytes=src.stat().st_size, start=args.start,
                requested_duration=args.duration, frames=[], audio=None,
                evidence="Extracted only. No playback, listening or QC implied.")
    if use_v:
        pts = re.findall(r"Parsed_showinfo.*?\bn:\s*\d+\s+pts:\s*-?\d+\s+pts_time:\s*([0-9.eE+-]+)", result.stderr)
        imgs = sorted(out.glob("frame-*.png"))
        if not imgs or len(pts) != len(imgs):
            raise RuntimeError("No frames or uncertain timestamps. Inspect the source time base.")
        meta["frames"] = [dict(file=p.name, source_seconds=round(args.start+float(t), 7))
                          for p,t in zip(imgs,pts)]
    if use_a:
        with wave.open(str(out/"listen.wav")) as wav:
            duration = wav.getnframes()/wav.getframerate()
        if duration == 0:
            raise RuntimeError("No audio samples in this interval")
        meta["audio"] = dict(file="listen.wav", audio_track=args.track, seconds=duration,
                             format="24 kHz mono PCM listening copy, source speed")
    (out/"window.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
    print(out, len(meta["frames"]), "frames", meta["audio"])


if __name__ == "__main__":
    main()
