#!/usr/bin/env python3
"""Create the one HyperFrames project for an edit: <edit>/hf/.

  setup_hf.py <edit dir> [--width 1920 --height 1080] [--fonts <dir>] [--hf 0.9.19]
  setup_hf.py <edit dir> --brand        only rewrite hf/brand.css from grade/palette.json

Runs `hyperframes init` (blank, pinned version), lays the skill's template over it
(index.html, main.js, cue-times.js, brand.css), copies the house libraries
(eases.js, captions.js, textbreak.js, three-kit.js) into hf/assets/lib/, and vendors gsap,
CustomEase and three into hf/assets/vendor/ so a render never fetches a library.
Never overwrites an existing hf/index.html or main.js: it refuses unless --force.
Then: `media.py proxies`, `media.py use proxies`, `media.py aroll`.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
GSAP, THREE = "3.15.0", "0.180.0"
NPX = "npx.cmd" if os.name == "nt" else "npx"
NPM = "npm.cmd" if os.name == "nt" else "npm"


def brand(edit: Path):
    pal_p = edit / "grade" / "palette.json"
    css = edit / "hf" / "brand.css"
    if not pal_p.exists():
        print("no grade/palette.json yet: brand.css keeps its defaults")
        return
    pal = json.loads(pal_p.read_text(encoding="utf-8-sig"))
    keys = {k: v for k, v in pal.items() if isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{3,8}", v)}
    block = ":root {\n" + "".join(f"  --{k.replace('_', '-')}: {v};\n" for k, v in keys.items()) + "}"
    old = css.read_text(encoding="utf-8") if css.exists() else ""
    new = re.sub(r":root\s*\{[^}]*\}", block, old, count=1) if ":root" in old else block + "\n" + old
    css.write_text(new, encoding="utf-8")
    print(f"brand.css: {', '.join(keys)} from palette.json ({pal.get('world', 'no world name')})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edit")
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--fonts", help="folder of font files to copy into hf/assets/fonts/")
    ap.add_argument("--hf", default="0.9.19", help="HyperFrames CLI version to pin")
    ap.add_argument("--brand", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    edit = Path(a.edit).resolve()
    hf = edit / "hf"
    if a.brand:
        return brand(edit)
    if (hf / "index.html").exists() and not a.force:
        sys.exit(f"{hf} already has index.html; pass --force to lay the template over it")

    if not (hf / "package.json").exists():
        subprocess.run([NPX, "--yes", f"hyperframes@{a.hf}", "init", "hf", "--example", "blank",
                        "--non-interactive", "--skip-skills", "--skip-transcribe"], cwd=edit, check=True)
    for f in (SKILL / "assets" / "hf-template").iterdir():
        shutil.copy2(f, hf / f.name)
    lib = hf / "assets" / "lib"
    lib.mkdir(parents=True, exist_ok=True)
    for f in ("eases.js", "captions.js", "textbreak.js", "three-kit.js"):
        shutil.copy2(SKILL / "assets" / f, lib / f)
    (hf / "cues").mkdir(exist_ok=True)

    vendor = hf / "assets" / "vendor"
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([NPM, "i", "--no-audit", "--no-fund", "--silent", f"gsap@{GSAP}", f"three@{THREE}"],
                       cwd=tmp, check=True)
        nm = Path(tmp) / "node_modules"
        vendor.mkdir(parents=True, exist_ok=True)
        for f in ("gsap.min.js", "CustomEase.min.js"):
            shutil.copy2(nm / "gsap" / "dist" / f, vendor / f)
        t = vendor / "three"
        shutil.rmtree(t, ignore_errors=True)
        t.mkdir()
        shutil.copy2(nm / "three" / "build" / "three.module.min.js", t / "three.module.min.js")
        shutil.copy2(nm / "three" / "build" / "three.core.min.js", t / "three.core.min.js")
        shutil.copytree(nm / "three" / "examples" / "jsm", t / "addons")
        shutil.copy2(nm / "three" / "LICENSE", t / "LICENSE")

    if a.fonts:
        dst = hf / "assets" / "fonts"
        dst.mkdir(parents=True, exist_ok=True)
        for f in Path(a.fonts).iterdir():
            if f.suffix.lower() in (".ttf", ".otf", ".woff", ".woff2"):
                shutil.copy2(f, dst / f.name)

    if (a.width, a.height) != (1920, 1080):
        for name in ("index.html", "main.js"):
            p = hf / name
            s = p.read_text(encoding="utf-8").replace("1920", str(a.width)).replace("1080", str(a.height))
            p.write_text(s, encoding="utf-8")

    cfg = hf / "hyperframes.json"
    if cfg.exists():  # media.py makes the graded proxies; HyperFrames should not make its own copies
        c = json.loads(cfg.read_text(encoding="utf-8"))
        c.setdefault("media", {})["autoProxy"] = False
        cfg.write_text(json.dumps(c, indent=2), encoding="utf-8")
    brand(edit)
    print(f"ready: {hf}\nnext: media.py proxies, media.py use proxies, media.py aroll")


if __name__ == "__main__":
    main()
