#!/usr/bin/env python3
"""Write edit/cues.json (for edit-sound) from the HyperFrames project's cue list.

  export_cues.py <edit dir>

Reads <edit>/hf/cue-times.js, the one cue list the page itself builds from:
  window.CUE_TIMES = {"cues": [{"id": "C04", "start": 12.0, "dur": 6.0,
    "events": [{"at": 0.48, "event": "object lands", "kind": "impact", "hint": "low soft thud"}]}]};
(`start` is output-timeline seconds, `at` is seconds from the cue's start; the file body must be JSON.)
Writes <edit>/cues.json: [{"cue": "C04", "t": 12.48, "event": ..., "kind": ..., "hint": ...}], sorted by time.
"""
import json, sys
from pathlib import Path

KINDS = {"whoosh", "impact", "pop", "draw", "type", "paper", "ambient", "riser", "hit"}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    edit = Path(sys.argv[1]).resolve()
    src = (edit / "hf" / "cue-times.js").read_text(encoding="utf-8-sig")
    reg = json.loads(src[src.index("{"): src.rindex("}") + 1])
    out, problems = [], []
    for c in reg["cues"]:
        for e in c.get("events", []):
            if e.get("kind") not in KINDS:
                problems.append(f"{c['id']}: unknown kind {e.get('kind')!r}")
            if not 0 <= e["at"] <= c["dur"]:
                problems.append(f"{c['id']}: event at {e['at']} s is outside the cue (0-{c['dur']} s)")
            out.append({"cue": c["id"], "t": round(c["start"] + e["at"], 3), "event": e.get("event", ""),
                        "kind": e.get("kind", ""), "hint": e.get("hint", "")})
    out.sort(key=lambda x: x["t"])
    (edit / "cues.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"cues.json: {len(out)} events from {len(reg['cues'])} cues")
    for p in problems:
        print("warning:", p)


if __name__ == "__main__":
    main()
