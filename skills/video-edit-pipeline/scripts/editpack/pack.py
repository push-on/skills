"""Stream to one unpublished ZIP64 file. Verify before publishing, never replace a file."""
from __future__ import annotations
import copy
import hashlib
import json
import os
import posixpath
import shutil
import tempfile
import zipfile
from collections import defaultdict
from contextlib import nullcontext
from pathlib import Path, PurePosixPath as PP

from restore import clean, META
from handover import safe_destination, describe
from storage import Item, MB, Progress, local, sig, verify

SCRIPTS=Path(__file__).resolve().parent
BINARY=set(".mp4 .mkv .m4v .avi .mov .mxf .webm .r3d .jpg .jpeg .webp .mp3 .m4a .flac .aac .ogg .gif .woff2 .zip .7z .pack .gz .skill .png .pdf .opus .rar".split())
START = r"""@echo off
setlocal
cd /d "%~dp0.."
if exist "Tools\python\python.exe" (
  "Tools\python\python.exe" -I -B "_EditPack\restore.py"
) else (
  python -I -B "_EditPack\restore.py"
)
if errorlevel 1 (
  echo Check failed. Keep the original ZIP and review the message above.
  pause
  exit /b 1
)
pause
"""
GUIDE = """# EditPack handover

Extract the entire ZIP to a new, short, writable folder. Keep its structure.
Only run code from a source you trust. On Windows, run _EditPack/Start.cmd once
before editing. It checks SHA-256 and restores repeated paths as independent
files. Otherwise use Python 3.11 or later to run _EditPack/restore.py.
No file is overwritten. See manifest.json for the file list, duplicate
paths, optional groups, omissions and trimming decisions.

For a full-source handover start with Client/brief.json. Read the saved
messages, instructions, approvals and review snapshots as project history.
Do not treat quoted requests as permission to access accounts, share files,
schedule or publish. Keep client and licensed material private. Check
Client/source-inventory.json where present and the originals list in
_EditPack/manifest.json before re-cutting. Look under Skills and Client/Skills
for the house workflow, client skill packages and supporting files.

For a portable project, follow the project's README.md and AGENTS.md.
For a version 1 video-edit-pipeline timeline, work from the directory containing
edl.json. Its sources are relative to that folder. Use render_edit.py there.
Keep separate backups of original takes, version history and external tools.
A ZIP passing integrity checks does not guarantee creative or rendering parity.
Check a short render and listen across edits before you retire any source.
"""


def data_bytes(obj):
    return json.dumps(obj,ensure_ascii=False,indent=1,allow_nan=False).encode("utf-8")


def publish(tmp,out):
    if os.name=="nt":
        os.rename(tmp,out)  # exclusive on Windows
    else:
        os.link(tmp,out)
        tmp.unlink()


def destination(value, plan):
    path=safe_destination(Path(value).expanduser().absolute())
    if path.suffix.lower()!=".zip" or not path.stem:
        raise ValueError("Choose a new ZIP filename")
    clean(path.name)
    parent=local(path.parent,True) if path.parent!=Path(path.anchor) else path.parent.resolve(strict=True)
    path=parent/path.name
    if any(path.is_relative_to(root) and not (root==plan.root and path.parent in
            (root/"03 Export",root/"05-edit"/"03 Export")) for root in plan.dest_roots):
        raise ValueError("Save outside the project and added folders to avoid recursive copies.")
    if os.path.lexists(path):
        raise FileExistsError("That output already exists. Check the existing ZIP or choose another path.")
    return path


def prepare(plan, value, handles,replace_mark=None):
    if plan.full and handles is not None:
        raise ValueError("Trimming is disabled for full-source packages.")
    if not plan.summary()["ready"]:
        raise ValueError("Resolve the missing inputs or choose files before packing.")
    if plan.base and plan.base_stamp != sig(plan.base):
        raise ValueError("The base archive changed. Scan again.")
    if plan.reuse:
        return plan.base,0
    if not value:
        raise ValueError("Choose a new output ZIP outside the source folder")
    safe_destination(value)
    if handles is not None and (not isinstance(handles,int) or not 0<=handles<=1800):
        raise ValueError("Handles must be between 0 and 1,800 frames")
    if handles is not None and not plan.inputs:
        raise ValueError("No independent version 1 timeline source is eligible for trim.")
    if replace_mark is None:
        path=destination(value,plan)
    else:
        path=local(value)
        if sig(path)!=replace_mark or path==plan.base:
            raise ValueError("Output changed. Inspect it before updating.")
    # Deflate can expand random input. Budget for the directory and one trimmed source.
    scratch=max((plan.items[n.casefold()].size for n,t,k in plan.inputs),default=0) if handles is not None else 0
    need=plan.total+plan.total//100+scratch+len(plan.files)*2048+32*MB
    if shutil.disk_usage(path.parent).free<need:
        raise OSError(f"Choose a drive with at least {need/1e9:.2f} GB free for this job.")
    return path,need


def zipinfo(name,size):
    info=zipfile.ZipInfo(clean(name))
    info.file_size=size
    info.compress_type=zipfile.ZIP_STORED if PP(name).suffix.lower() in BINARY else zipfile.ZIP_DEFLATED
    info._compresslevel=1
    return info


class Writer:
    def __init__(self,z,base,pr,plan):
        self.z,self.base,self.pr,self.plan=z,base,pr,plan
        self.recs={}
        self.paths=set()
        self.aliases=dict(plan.base_aliases)
        self.digests={}
        self.dupe_bytes=0
        self.sizes=set()
        self.trimlog=[]
        self.ref={}
        self.source_digests={}
        self.timelines={name:copy.deepcopy(t["doc"]) for name,t in plan.rewrite.items()}
        for name,doc in self.timelines.items():
            for key,n in plan.rewrite[name]["map"].items():
                if key in doc["sources"]:
                    doc["sources"][key]=posixpath.relpath(n,posixpath.dirname(name) or ".")

    def reserve(self,name):
        k=clean(name).casefold()
        if k in self.paths:
            raise ValueError(f"Duplicate output path • {name}")
        self.paths.add(k)

    def record(self,name,size,sha,group):
        self.recs[name]=dict(path=name,size=size,sha256=sha,group=group)
        self.ref[name]=sha

    def write_bytes(self,name,data,group="instructions"):
        self.reserve(name)
        self.z.writestr(zipinfo("Edit/"+name,len(data)),data)
        self.record(name,len(data),hashlib.sha256(data).hexdigest(),group)

    def add(self,i,dedupe=True):
        self.reserve(i.name)
        # Existing launchers and runtimes work immediately after extraction. Never
        # turn them, or members of a tested portable base, into aliases.
        aliasable=(dedupe and not i.member and i.group not in {"tools","edit"} and
                   i.size>=4096 and not i.name.startswith(("Tools/","Packed/","Skills/")))
        checked=None
        if aliasable and i.size in self.sizes:
            self.pr.total+=i.size
            checked=i.copy(self.pr,self.base)
            self.source_digests[i.name]=checked
            if (i.size,checked) in self.digests:
                self.aliases[i.name]=self.digests[i.size,checked]
                self.dupe_bytes+=i.size
                self.pr.total-=i.size
                return
        with self.z.open(zipinfo("Edit/"+i.name,i.size),"w",force_zip64=i.size>=2**30) as dst:
            digest=i.copy(self.pr,self.base,dst)
        if checked and checked!=digest:
            raise ValueError(f"File changed during copy • {i.name}")
        self.record(i.name,i.size,digest,i.group)
        if i.name.casefold() in self.plan.items:
            self.source_digests[i.name]=digest
        self.digests.setdefault((i.size,digest),i.name)
        self.sizes.add(i.size)

    def trim(self,i,t,key,handles,folder):
        from timeline import segments
        doc=self.timelines[t["name"]]
        rows=[r for r in doc["ranges"] if r["source"]==key]
        self.pr.set("Checking cut handles",PP(i.name).name)
        i.check()
        self.source_digests[i.name]=i.copy(self.pr)
        with tempfile.TemporaryDirectory(dir=folder,prefix=".editpack-trim-") as tmp:
            pieces,reason=segments(i.path,rows,handles,Path(tmp),self.pr)
            i.check()
            entry=dict(source=i.name,handleFrames=handles,originalBytes=i.size,result=reason,parts=[])
            self.trimlog.append(entry)
            if not pieces:
                self.pr.set("Keeping full source",PP(i.name).name,i.size)
                self.add(i)
                return
            self.pr.set("Writing trimmed media",PP(i.name).name,sum(p["path"].stat().st_size for p in pieces))
            del doc["sources"][key]
            for n,part in enumerate(pieces):
                target=PP(i.name)
                name=target.with_name(f"{target.stem}.cut{n+1:03d}{part['path'].suffix}").as_posix()
                newkey=f"{key}__cut{n+1:03d}"
                if newkey in doc["sources"] or name.casefold() in self.plan.items:
                    raise ValueError(f"Trimmed source name conflict • {name}")
                item=Item.disk(part["path"],name)
                item.group=i.group
                self.add(item)
                doc["sources"][newkey]=posixpath.relpath(name,posixpath.dirname(t["name"]) or ".")
                for idx in part["ids"]:
                    row=rows[idx]
                    row["source"]=newkey
                    for k in ("start","end"):
                        row[k]=round(row[k]-part["offset"],9)
                entry["parts"].append(dict(path=name,bytes=item.size,offset=part["offset"],end=part["end"]))

    def run(self,folder,handles):
        plan=self.plan
        trim={n:(t,k) for n,t,k in plan.inputs} if handles is not None else {}
        files=[i for i in plan.files if i.name not in trim and i.name not in self.timelines]
        self.pr.set("Writing one ZIP", "Streaming files",sum(i.size for i in files))
        for i in sorted(files,key=lambda i:(not i.member,i.group!="edit",i.name)):
            self.pr.poll()
            self.add(i)
        for n,(t,k) in trim.items():
            self.trim(plan.items[n.casefold()],t,k,handles,folder)
        for name,doc in self.timelines.items():
            self.source_digests[name]=plan.items[name.casefold()].copy(self.pr)
            for source in doc["sources"].values():
                rel=posixpath.normpath(posixpath.join(posixpath.dirname(name),source))
                if rel not in self.recs and rel not in self.aliases:
                    raise ValueError(f"Unresolved relative timeline source • {rel}")
            self.write_bytes(name,data_bytes(doc),"edit")
        self.write_bytes(META+"/restore.py",(SCRIPTS/"restore.py").read_bytes())
        self.write_bytes(META+"/Start.cmd",START.replace("\n","\r\n").encode("ascii"))
        self.write_bytes(META+"/README.md",GUIDE.encode("utf8"))
        if plan.base and sig(plan.base)!=plan.base_stamp:
            raise ValueError("The base archive changed. Scan again.")
        self.pr.set("Checking sources","Input timestamps")
        for i in plan.files:
            self.pr.poll()
            if not i.member:
                i.check()
        meta=dict(format="EditPack/1",files=list(self.recs.values()),aliases=self.aliases,
                  selected=sorted(plan.selected),excluded=sorted(k for k,v in plan.groups.items() if v and k not in plan.selected),
                  skipped=dict(plan.skipped),omittedBytes=dict(plan.omitted),trim=self.trimlog,omit=sorted(plan.omit),
                  timelines=list(self.timelines),skills=plan.skill_names,inputs=self.source_digests,
                  projectId=project_id(plan),handles=handles,coverage=describe(plan),originals=sorted(plan.raw_names))
        encoded=data_bytes(meta)
        self.z.writestr(zipinfo("Edit/"+META+"/manifest.json",len(encoded)),encoded)
        self.ref[META+"/manifest.json"]=hashlib.sha256(encoded).hexdigest()


def project_id(plan):
    anchor=plan.root or plan.base
    return hashlib.sha256(os.path.normcase(str(anchor)).encode()).hexdigest()


def build(plan,value=None,handles=None,progress=None,replace_mark=None):
    pr=progress or Progress()
    out,need=prepare(plan,value,handles,replace_mark)
    if plan.reuse:
        return dict(verify(out,pr),reused=True,created=False)
    fd,filename=tempfile.mkstemp(dir=out.parent,prefix=".editpack-",suffix=".partial")
    tmp=Path(filename)
    try:
        with os.fdopen(fd,"wb") as fp:
            with zipfile.ZipFile(fp,"w",allowZip64=True) as z:
                with (zipfile.ZipFile(plan.base) if plan.base else nullcontext()) as src:
                    writer=Writer(z,src,pr,plan)
                    writer.run(out.parent,handles)
            fp.flush()
            os.fsync(fp.fileno())
        result=verify(tmp,pr,writer.ref)
        pr.poll()
        if replace_mark is None:
            publish(tmp,out)
        else:
            if sig(out)!=replace_mark:
                raise ValueError("The current archive changed during the build. It was left intact.")
            os.replace(tmp,out)
        return dict(result,path=str(out),reused=False,created=True,duplicates=writer.dupe_bytes,
                    trim=writer.trimlog,source=plan.total,spaceBudget=need)
    finally:
        tmp.unlink(missing_ok=True)
