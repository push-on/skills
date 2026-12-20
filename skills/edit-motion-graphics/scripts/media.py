#!/usr/bin/env python3
"""Footage for the one HyperFrames project: graded proxies to preview on, graded finals to render from.

Never touches the originals. Everything it writes lives in <edit>/cache/ and can be deleted.

  media.py proxies <edit dir> [--lut grade/grade_v3.cube] [--width 960]
  media.py finals  <edit dir> [--lut ...] [--crf 12]
  media.py use     <edit dir> proxies|finals      point hf/assets/footage at one set (same file names)
  media.py aroll   <edit dir> [--audio clips|mix]  write the A-roll clips into hf/index.html
  media.py status  <edit dir>
  media.py clean   <edit dir> [--keep-proxies]

Reads <edit>/edl.json (video-use format: {"sources": {id: path}, "ranges": [{source, start, end}]}).
Each EDL range becomes cache/proxies/r000.mp4 and cache/finals/r000.mp4: the same range with the same
handle, so the two sets are interchangeable and `use` only swaps a folder link.
Writes <edit>/cache/media.json: {"fps": "24000/1001", "handle": 0.5,
  "ranges": {"r000": {"source", "start", "end", "mediaStart", "proxy": digest, "final": digest}}}.
The LUT defaults to the highest grade/grade_vN.cube; pass --lut none for ungraded.
A regrade or recut rebuilds only the ranges whose source, times, LUT or settings changed.
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys
from fractions import Fraction
from pathlib import Path

CAP_GB = 20  # warn above this
BEGIN, END = "<!-- aroll:begin (media.py aroll writes this block) -->", "<!-- aroll:end -->"
LINKS = ("storyboard", "broll", "mix", "captions", "grade")  # hf/assets/<name> -> edit/<name>


def lut_path(edit: Path, arg):
    if arg == "none":
        return None
    if arg:
        p = Path(arg)
        return p if p.is_absolute() else (edit / p)
    cubes = sorted((edit / "grade").glob("grade_v*.cube"),
                   key=lambda p: int(re.search(r"v(\d+)", p.stem).group(1)))
    return cubes[-1] if cubes else None


def digest(*parts) -> str:
    h = hashlib.sha1()
    for p in parts:
        if isinstance(p, Path) and p.is_file():
            st = p.stat()
            h.update(f"{p.resolve()}|{st.st_size}|{st.st_mtime_ns}".encode())
        else:
            h.update(str(p).encode())
        h.update(b"\0")
    return h.hexdigest()[:10]


def ff_path(p: Path) -> str:
    # ffmpeg filter arguments need ':' and '\' escaped (Windows drive letters)
    return str(p).replace("\\", "/").replace(":", "\\:")


TAG = "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"
FULL_RANGE = False  # set by --full-range (Sony XAVC and others that write full-range data)


def vf_chain(lut, tail: str) -> str:
    # decode into float (full range when the camera writes it), tetrahedral LUT in float, then the tail
    head = ("scale=in_range=pc:out_range=pc," if FULL_RANGE else "") + "format=gbrpf32le"
    mid = f",lut3d=file='{ff_path(lut)}':interp=tetrahedral" if lut else ""
    return head + mid + "," + tail


def run(cmd):
    print(" ".join(f'"{c}"' if " " in c else c for c in cmd), flush=True)
    subprocess.run(cmd, check=True)


def src_of(edl, edit: Path, sid: str) -> Path:
    p = Path(edl["sources"][sid])
    return p if p.is_absolute() else (edit / p)


def probe_fps(src: Path) -> str:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=r_frame_rate", "-of", "csv=p=0", str(src)],
                         capture_output=True, text=True, check=True).stdout.strip()
    return out or "30"


def load(edit: Path):
    edl = json.loads((edit / "edl.json").read_text(encoding="utf-8-sig"))
    cache = edit / "cache"
    mp = cache / "media.json"
    man = json.loads(mp.read_text(encoding="utf-8-sig")) if mp.exists() else {}
    man.setdefault("ranges", {})
    if "fps" not in man:
        first = edl["ranges"][0]["source"]
        man["fps"] = str(edl.get("fps") or probe_fps(src_of(edl, edit, first)))
    return edl, cache, man, mp


def build(a, kind: str):
    edit = Path(a.edit).resolve()
    edl, cache, man, mp = load(edit)
    lut = lut_path(edit, a.lut)
    man["handle"] = a.handle
    out_dir = cache / kind
    out_dir.mkdir(parents=True, exist_ok=True)
    made, src_fps = 0, {}
    for i, r in enumerate(edl["ranges"]):
        rid = f"r{i:03d}"
        src = src_of(edl, edit, r["source"])
        if src not in src_fps:
            src_fps[src] = Fraction(probe_fps(src))
        f = src_fps[src]
        # start the cached file exactly on a source frame, so mediaStart is exact (ffmpeg -ss picks
        # the frame whose interval contains the time, which would start a frame early)
        first = int(Fraction(max(0.0, float(r["start"]) - a.handle)).limit_denominator(100000) * f)
        s = float(first / f)
        e = float(r["end"]) + a.handle
        setting = a.width if kind == "proxies" else a.crf
        d = digest(src, lut or "nolut", lut if lut else "", round(s, 3), round(e, 3), kind, setting, FULL_RANGE)
        entry = man["ranges"].setdefault(rid, {})
        entry.update({"source": r["source"], "start": float(r["start"]), "end": float(r["end"]),
                      "mediaStart": round(float(r["start"]) - s, 6)})
        out = out_dir / f"{rid}.mp4"
        if out.exists() and entry.get(kind) == d:
            entry[kind + "Start"] = entry["mediaStart"]
            continue
        if kind == "proxies":
            vf = vf_chain(lut, f"scale={a.width}:-2:out_range=tv,format=yuv420p,{TAG}")
            enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-g", "1",
                   "-c:a", "aac", "-b:a", "128k"]
        else:
            # yuv444p16le keeps 16-bit after the LUT; one dithered step to 8-bit at the encode
            vf = vf_chain(lut, "format=yuv444p16le,scale=out_range=tv,format=yuv420p," + TAG)
            enc = ["-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf), "-c:a", "aac", "-b:a", "320k"]
        seek = s + float(Fraction(1, 4) / f)  # a quarter frame in: unambiguously inside frame `first`
        run(["ffmpeg", "-hide_banner", "-y", "-ss", f"{seek:.6f}", "-i", str(src), "-t", f"{e - s:.3f}",
             "-vf", vf, *enc, "-movflags", "+faststart", str(out)])
        entry[kind] = d
        entry[kind + "Start"] = entry["mediaStart"]  # the offset this file was cut with
        made += 1
    write(man, mp, edl)
    print(f"{kind}: {made} built, {len(edl['ranges']) - made} unchanged (LUT: {lut.name if lut else 'none'})")


def write(man, mp: Path, edl):
    keep = {f"r{i:03d}" for i in range(len(edl["ranges"]))}
    man["ranges"] = {k: v for k, v in sorted(man["ranges"].items()) if k in keep}
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(man, indent=1), encoding="utf-8")
    stale = [p for p in mp.parent.glob("*/r*.mp4") if p.stem not in keep]
    for p in stale:
        p.unlink()
    if stale:
        print(f"removed {len(stale)} stale cache files")
    gb = size(mp.parent) / 1e9
    if gb > CAP_GB:
        print(f"warning: cache is {gb:.1f} GB (cap {CAP_GB} GB). Run `media.py clean` after the final.")


def link(target: Path, at: Path):
    """Folder link that needs no admin rights: a junction on Windows, a symlink elsewhere."""
    if at.is_symlink() or at.exists():
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "rmdir", str(at)], check=True)  # removes the link, not the target
        else:
            at.unlink()
    at.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(at), str(target)], check=True, capture_output=True)
    else:
        at.symlink_to(target, target_is_directory=True)


def cmd_use(a):
    edit = Path(a.edit).resolve()
    src = edit / "cache" / a.set
    if not src.exists():
        sys.exit(f"{src} does not exist: run `media.py {a.set}` first")
    edl, _, man, mp = load(edit)
    stale = [rid for rid, e in man["ranges"].items()
             if e.get(a.set + "Start") != e.get("mediaStart") or not (src / f"{rid}.mp4").exists()]
    if len(man["ranges"]) != len(edl["ranges"]) or stale:
        sys.exit(f"{a.set} are out of date for {', '.join(stale) or 'the current EDL'}: run `media.py {a.set}` first")
    man["active"] = a.set
    mp.write_text(json.dumps(man, indent=1), encoding="utf-8")
    assets = edit / "hf" / "assets"
    link(src, assets / "footage")
    for name in LINKS:
        (edit / name).mkdir(exist_ok=True)
        if not (assets / name).exists():
            link(edit / name, assets / name)
    print(f"hf/assets/footage -> cache/{a.set}")


def snap(t: float, fps: Fraction) -> float:
    return round(float(round(Fraction(t).limit_denominator(100000) * fps) / fps), 6)


def cmd_aroll(a):
    edit = Path(a.edit).resolve()
    edl, cache, man, mp = load(edit)
    if not man["ranges"]:
        sys.exit("no ranges in cache/media.json: run `media.py proxies` first")
    act = man.get("active")
    if act and any(e.get(act + "Start") != e.get("mediaStart") for e in man["ranges"].values()):
        sys.exit(f"hf/assets/footage points at {act}, which were cut for an older EDL: run `media.py {act}` first")
    fps = Fraction(man["fps"])
    lines, t, cuts = [], 0.0, []
    for i, r in enumerate(edl["ranges"]):
        rid = f"r{i:03d}"
        dur = float(r["end"]) - float(r["start"])
        start, end = snap(t, fps), snap(t + dur, fps)
        if i:
            cuts.append(start)
        sound = 'data-has-audio="true"' if a.audio == "clips" else "muted"
        lines.append(f'      <video class="clip aroll" id="{rid}" src="assets/footage/{rid}.mp4" '
                     f'data-start="{start}" data-duration="{round(end - start, 6)}" '
                     f'data-media-start="{man["ranges"][rid]["mediaStart"]}" {sound} playsinline></video>')
        t += dur
    total = snap(t, fps)
    lines.append(f"      <script>window.CUTS = {json.dumps(cuts)}; window.EDIT_END = {total};</script>")
    if a.audio == "mix":
        lines.append(f'      <audio id="mix" src="assets/mix/mix.wav" data-start="0" data-duration="{total}" '
                     f'data-has-audio="true"></audio>')
    page = edit / "hf" / "index.html"
    html = page.read_text(encoding="utf-8")
    if BEGIN not in html or END not in html:
        sys.exit(f"{page} has no A-roll markers; put these two lines inside #cam:\n{BEGIN}\n{END}")
    head, rest = html.split(BEGIN, 1)
    _, tail = rest.split(END, 1)
    html = head + BEGIN + "\n" + "\n".join(lines) + "\n      " + END + tail
    # every element marked data-edit-span lasts the whole edit (root, #cam, layer containers)
    html = re.sub(r'<[^>]*\bdata-edit-span\b[^>]*>',
                  lambda m: re.sub(r'data-duration="[^"]*"', f'data-duration="{total}"', m.group(0)), html)
    page.write_text(html, encoding="utf-8")
    print(f"A-roll: {len(edl['ranges'])} clips, {total:.3f} s at {fps} fps, audio from {a.audio}")


def size(p: Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.exists() else 0


def cmd_status(a):
    cache = Path(a.edit).resolve() / "cache"
    for sub in ("proxies", "finals"):
        d = cache / sub
        n = len(list(d.glob("*.mp4"))) if d.exists() else 0
        print(f"{sub:8} {n:4} files  {size(d) / 1e9:6.2f} GB")
    print(f"total    {size(cache) / 1e9:6.2f} GB (cap {CAP_GB} GB)")
    hf_cache = Path(os.environ.get("HYPERFRAMES_CACHE_DIR", Path.home() / ".cache" / "hyperframes"))
    print(f"HyperFrames cache {hf_cache}: {size(hf_cache) / 1e9:.2f} GB")


def cmd_clean(a):
    cache = Path(a.edit).resolve() / "cache"
    targets = ["finals"] if a.keep_proxies else ["finals", "proxies"]
    for t in targets:
        shutil.rmtree(cache / t, ignore_errors=True)
    mp = cache / "media.json"
    if mp.exists():
        man = json.loads(mp.read_text(encoding="utf-8-sig"))
        for e in man.get("ranges", {}).values():
            for t in targets:
                e.pop(t, None)
        mp.write_text(json.dumps(man, indent=1), encoding="utf-8")
    print("cleaned: " + ", ".join(targets))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("proxies"); p.add_argument("edit"); p.add_argument("--lut")
    p.add_argument("--width", type=int, default=960); p.add_argument("--handle", type=float, default=0.5)
    p.set_defaults(fn=lambda a: build(a, "proxies"), crf=None)
    p = sub.add_parser("finals"); p.add_argument("edit"); p.add_argument("--lut")
    p.add_argument("--crf", type=int, default=12); p.add_argument("--handle", type=float, default=0.5)
    p.set_defaults(fn=lambda a: build(a, "finals"), width=None)
    p = sub.add_parser("use"); p.add_argument("edit"); p.add_argument("set", choices=["proxies", "finals"])
    p.set_defaults(fn=cmd_use)
    p = sub.add_parser("aroll"); p.add_argument("edit"); p.add_argument("--audio", choices=["clips", "mix"], default="clips")
    p.set_defaults(fn=cmd_aroll)
    p = sub.add_parser("status"); p.add_argument("edit"); p.set_defaults(fn=cmd_status)
    p = sub.add_parser("clean"); p.add_argument("edit"); p.add_argument("--keep-proxies", action="store_true")
    p.set_defaults(fn=cmd_clean)
    for s in sub.choices.values():
        s.add_argument("--full-range", action="store_true", help="source writes full-range data (e.g. Sony XAVC)")
    a = ap.parse_args()
    global FULL_RANGE
    FULL_RANGE = a.full_range
    try:
        a.fn(a)
    except subprocess.CalledProcessError as e:
        sys.exit(f"command failed: {e}")


if __name__ == "__main__":
    main()
