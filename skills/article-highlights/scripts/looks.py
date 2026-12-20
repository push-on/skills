"""Look up private reference frames by editorial purpose or exact frame ID."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "assets" / "style-sheets"
items = json.loads((ROOT / "index.json").read_text(encoding="utf-8"))
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--job", choices=sorted({i["job"] for i in items}))
p.add_argument("--channel", help="Aevy, Johnny, Vox or Full Disclosure")
p.add_argument("--id", nargs="+", type=int)
args = p.parse_args()
results = [
    r
    for r in items
    if (not args.job or args.job == r["job"])
    and (not args.channel or args.channel.casefold() in r["channel"].casefold())
    and (not args.id or r["id"] in args.id)
]
if not results:
    p.error("No matching frame. Try a broader job or channel.")
for r in results:
    print(
        f"{r['id']}  {r['channel']}  {r['job']}  {r['sheet']} row {r['row']} col {r['column']}"
    )
    print(r["application"])
    print(r["url"])
