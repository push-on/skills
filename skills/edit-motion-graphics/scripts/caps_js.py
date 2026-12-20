#!/usr/bin/env python3
"""Wrap Scribe caps for the HyperFrames page: <caps.json> -> <edit>/hf/caps.js (window.CAPS = [...];).

  caps_js.py <draft>.deepgram.caps.json <edit dir>

Scribe `-s caps` on the current draft gives times on the output timeline, which is the page's timeline.
Re-run after every recut: captions follow the draft they were transcribed from.
"""
import json, sys
from pathlib import Path


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    caps = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
    out = Path(sys.argv[2]).resolve() / "hf" / "caps.js"
    out.write_text("window.CAPS = " + json.dumps(caps, ensure_ascii=False) + ";\n", encoding="utf-8")
    words = sum(len(line) for g in caps for line in g["lines"])
    print(f"{out}: {len(caps)} groups, {words} words")


if __name__ == "__main__":
    main()
