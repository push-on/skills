#!/usr/bin/env python3
"""Check this machine for the video-edit pipeline (Windows, macOS, Linux). Changes nothing.

  python check_setup.py            (Windows: python -X utf8 check_setup.py)

Prints OK / MISSING per tool, the install command for this OS, and whether transcription keys are set
(it never prints key values). Exit code 0 = core tools present.
"""
import importlib.util
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

OS = {"Windows": "win", "Darwin": "mac"}.get(platform.system(), "linux")
INSTALL = {
    "ffmpeg": {"win": "winget install Gyan.FFmpeg", "mac": "brew install ffmpeg", "linux": "sudo apt install ffmpeg"},
    "node": {"win": "winget install OpenJS.NodeJS.LTS", "mac": "brew install node", "linux": "sudo apt install nodejs npm"},
    "git": {"win": "winget install Git.Git", "mac": "xcode-select --install", "linux": "sudo apt install git"},
    "pylibs": {k: f"{'python' if k == 'win' else 'python3'} -m pip install numpy scipy pillow" for k in ("win", "mac", "linux")},
}


def ver(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return (out.stdout or out.stderr).strip().splitlines()[0][:70]
    except Exception:
        return None


def row(name, ok, info, fix=""):
    print(f"{'OK     ' if ok else 'MISSING'}  {name:22s} {info or ''}{'' if ok or not fix else '   -> ' + fix}")
    return ok


def main():
    print(f"{platform.system()} {platform.release()} ({platform.machine()}), Python {sys.version.split()[0]}\n")
    core = True
    core &= row("ffmpeg", bool(shutil.which("ffmpeg")), ver(["ffmpeg", "-version"]), INSTALL["ffmpeg"][OS])
    core &= row("ffprobe", bool(shutil.which("ffprobe")), "", INSTALL["ffmpeg"][OS])
    core &= row("python >= 3.10", sys.version_info >= (3, 10), sys.version.split()[0])
    libs = [m for m in ("numpy", "scipy", "PIL") if importlib.util.find_spec(m) is None]
    core &= row("numpy scipy pillow", not libs, "missing: " + " ".join(libs) if libs else "", INSTALL["pylibs"][OS])
    row("node (motion gfx)", bool(shutil.which("node")), ver(["node", "-v"]), INSTALL["node"][OS])
    row("git", bool(shutil.which("git")), ver(["git", "--version"]), INSTALL["git"][OS])
    if shutil.which("ffmpeg"):
        enc = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
        hw = [e for e in ("hevc_nvenc", "h264_nvenc", "hevc_videotoolbox", "h264_qsv", "hevc_amf") if e in enc]
        row("GPU encoders", bool(hw), ", ".join(hw) or "none (CPU encode is fine)")
        f = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
        row("ffmpeg lut3d filter", " lut3d " in f, "")
    row("scribe (transcriber)", bool(shutil.which("scribe")), "optional; or Deepgram / ElevenLabs / Whisper")
    row("reviewroom", bool(shutil.which("reviewroom")), "optional", "npm install -g github:push-on/review-room#release")
    envf = Path.cwd() / ".env"
    text = envf.read_text(errors="ignore") if envf.exists() else ""
    for k in ("DEEPGRAM_API_KEY", "ELEVENLABS_API_KEY"):
        row(k, bool(os.environ.get(k)) or f"{k}=" in text, "set (value hidden)" if os.environ.get(k) or f"{k}=" in text else "not set (only needed for that engine)")
    fonts = {"win": [Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts", Path.home() / "AppData/Local/Microsoft/Windows/Fonts"],
             "mac": [Path("/System/Library/Fonts"), Path("/Library/Fonts"), Path.home() / "Library/Fonts"],
             "linux": [Path("/usr/share/fonts"), Path.home() / ".local/share/fonts", Path.home() / ".fonts"]}[OS]
    names = " ".join(p.name.lower() for d in fonts if d.exists() for p in d.rglob("*") if p.suffix.lower() in (".ttf", ".otf", ".ttc"))
    for f in ("helveticaneue", "noirrit"):
        row(f"font {f}", f in names.replace(" ", "").replace("-", ""), "brand font (copy into the composition's fonts/ folder too)")
    print("\ncore tools ready" if core else "\ninstall the MISSING core tools above, then run this again")
    sys.exit(0 if core else 1)


if __name__ == "__main__":
    main()
