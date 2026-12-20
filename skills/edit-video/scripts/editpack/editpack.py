"""Command line entry point. Python 3.11 or newer, no pip installation."""
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0,str(HERE))

import argparse
import json
import time
from audit import compare, duplicates
from finish import configure, finish
from pack import build
from storage import Progress, verify
from handover import capture


def cli():
    parser=argparse.ArgumentParser(description="Pack an editable project once. No uploads, media deletion or project execution.")
    sub=parser.add_subparsers(dest="op",required=True)
    c=sub.add_parser("capture",help="Fingerprint the full source files before editing without copying them")
    c.add_argument("root")
    c.add_argument("--raw-dir",dest="raw_dirs",action="append",default=[])
    c.add_argument("--dry-run",action="store_true",help="List names and sizes without writing")
    c.add_argument("--extend",action="store_true",help="Allow additional originals, never changes or removals")
    for cmd,desc in [("scan","Inventory a folder or existing handover"),("pack","Write a new archive from selected inputs"),
                     ("finish","Finish the edit with one reusable verified handover")]:
        p=sub.add_parser(cmd,help=desc)
        p.add_argument("root",nargs="?",help="Project folder")
        p.add_argument("--base",help="Portable ZIP to reuse or supplement")
        p.add_argument("--client-dir",help="External folder with brief.json, client messages, decisions and attachments")
        p.add_argument("--raw-dir",dest="raw_dirs",action="append",default=[],help="Additional complete camera/card/media folder")
        if cmd!="finish":
            p.add_argument("--compact",action="store_true",help="Separate working copy only. Never use for a final handover.")
        p.add_argument("--add",action="append",default=[],dest="extra",help="Add an external file, folder or skill")
        p.add_argument("--skill",action="store_true",help="Include the installed edit-video and stage skills (automatic with finish)")
        p.add_argument("--include",action="append",default=[],help="Add a group ID from scan")
        p.add_argument("--exclude",action="append",default=[],help="Omit an optional group ID")
        p.add_argument("--omit",action="append",default=[],help="Exclude a specific optional path")
        p.add_argument("--used",action="append",default=[],help="Select working assets and exports. Full handovers always keep original recordings and client records.")
        p.add_argument("--require",action="append",default=[],help="Require a matching project-relative path or glob")
        p.add_argument("--skip",action="append",default=[],help="Exclude a project-relative glob")
        if cmd!="scan":
            p.add_argument("--output","-o",help="ZIP output path")
            opts=p.add_mutually_exclusive_group()
            if cmd=="pack":
                opts.add_argument("--handles",type=int,help="Trim only an explicitly requested --compact working copy")
            opts.add_argument("--whole",action="store_true",help="Keep full timeline sources")
        if cmd=="finish":
            p.add_argument("--dry-run",action="store_true",help="Plan without writing or verifying an archive")
            p.add_argument("--reviewed",action="store_true",help="Acknowledge reviewed warnings only")
            p.add_argument("--refresh",action="store_true",help="Authorize replacing a changed managed ZIP after the new ZIP verifies")
            p.add_argument("--allow-removed",action="store_true",help="Permit previously packed paths to be dropped during explicit refresh")
    sub.add_parser("verify",help="Read and verify every ZIP entry in place").add_argument("path")
    sub.add_parser("duplicates",help="Check loose files and separate hard links").add_argument("path")
    c=sub.add_parser("compare",help="Hash a ZIP or folder against one or more locations")
    c.add_argument("candidate")
    c.add_argument("keepers",nargs="+")
    a=parser.parse_args()
    def emit(info):
        if sys.stderr and sys.stderr.isatty():
            pct=f" {info['done']/info['total']:.0%}" if info["total"] else ""
            print("\r"+(info["stage"]+pct+" "+info["title"])[:96].ljust(96),file=sys.stderr,end="",flush=True)
    pr=Progress(emit)
    if a.op in ("scan","pack","finish"):
        if a.base and (a.used or a.require or a.skip):
            parser.error("Path rules apply to folder packaging. Use --include or --omit for a portable base.")
        a.rules=dict(used=a.used,required=a.require,exclude=a.skip)
        if a.op=="finish":
            result=finish(vars(a),pr)
        else:
            plan=configure(vars(a),pr)
            result=plan.summary() if a.op=="scan" else build(plan,a.output,a.handles,pr)
    elif a.op=="capture":
        result=capture(a.root,a.raw_dirs,pr,a.dry_run,a.extend)
    elif a.op=="verify":
        result=verify(a.path,pr)
    elif a.op=="compare":
        result=compare(a.candidate,a.keepers,pr)
    else:
        result=duplicates(a.path,pr)
    print(json.dumps(result,indent=2))
    return 0 if result.get("ready",True) else 2


if __name__=="__main__":
    try:
        sys.exit(cli())
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as exc:
        print(json.dumps(dict(error=str(exc) or type(exc).__name__,created=False)),file=sys.stderr)
        sys.exit(1)
