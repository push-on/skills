"""Full-source handover policy. Input documents are records, never code or instructions."""
from __future__ import annotations

import json
import os
import io
from collections import Counter
from pathlib import Path, PurePosixPath as PP
import re
import zipfile

from storage import inventory, local, Progress, read_json, Item, sig
from restore import clean

# Includes camera and recorder formats even when no sequence used the take.
RECORDINGS = set(("""
.mp4 .m4v .mov .mxf .avi .webm .mpg .mpeg .mpe .m2v .vob .mkv .wmv .asf .dv .m2t .m2ts .mts
.r3d .braw .crm .cine .ari .arx .arriraw .dng .cdng .mlv .nev .nraw .zraw .mxf .insv .360 .lrv
.mxfop1a .mod .tod .h264 .264 .h265 .265 .hevc .av1 .flv .3gp .3g2 .ogv .mjpeg .mjpg .yuv .rmd .bim
.wav .bwf .w64 .rf64 .mp3 .flac .m4a .aif .aiff .aifc .aac .ogg .opus .wma .ac3 .mka .caf .au .amr
""").split())
CARDS={"raw","raws","raw footage","raw files","01 raw","01 footage","footage","originals","camera originals",
       "camera","cameras","recordings","04-recording","04-recordings","a-roll","01 a-roll","b-roll","02 b-roll",
       "aroll","broll","screen capture","screen recordings","screen recording","audio originals","dcim","avchd",
       "xdroot","bpav","card","rushes","source media","raw video","raw audio","source footage","stock footage"}
ASSETS={"01 assets","assets","stock","envato","original assets"}
EXPORTS={"03 export","exports","masters"}
CLIENT="Client/brief.json"
CAPTURE="Client/source-inventory.json"
POLICY="full-sources-v1"
SENSITIVE=re.compile(r"(?i)(?:-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|(?:bearer\s+|sk-(?:proj-)?)[a-z0-9_.-]{22,}|[?&](?:access_token|refresh_token|signature|x-amz-signature|rlkey)=[^\s&]+|(?:password|authorization|api[_ -]?key|secret[_ -]?key)\s*[\x22']?\s*[:=]\s*[\x22']?[a-z0-9_+/.-]{12,})")


def safe_destination(path):
    """No Codex scratch outputs. Never use an output directory as the archive store."""
    for p in (Path(path).absolute(),Path(path).resolve(strict=False)):
        parts=[x.casefold() for x in p.parts]
        if "outputs" in parts and ("codex" in parts or ".codex" in parts):
            raise ValueError("Keep Codex outputs clear. Choose the project's delivery drive.")
    return Path(path)


def original(name):
    """Recognize original media independently of the EDL and legacy selection rules."""
    p=PP(name.casefold())
    dirs=set(p.parts[:-1])
    if dirs & CARDS:
        return True
    if dirs & EXPORTS:
        return False
    if p.parts[0] in {"skills","tools","_editpack","packed","client"}:
        return False
    if p.suffix not in RECORDINGS:
        return False
    if dirs & ASSETS or len(p.parts)==1:
        return True
    # Only generated edit products may be omitted. A named camera/card tree above
    # still wins when nested inside a project, a revision folder, or a cache.
    if "02 project files" in dirs and "edit" in dirs:
        if ("screen" in dirs and p.stem.isdigit() or {"film","grade"}<=dirs
                or "short" in dirs and p.name=="cut.wav"):
            return False
        if dirs & {"clips_draft","clips_final","verify","mix","layers","revisions"}:
            return False
        if ("clips" in dirs and re.fullmatch(r"\d+_\d+_\d+",p.stem)
                or "analysis" in dirs and re.fullmatch(r"match\d+|testgl",p.stem)
                or "short" in dirs and re.fullmatch(r"camera(?:_\d+_\d+)?|picture(?:_v\d+)?",p.stem)
                or "review" in dirs and "rough" in p.stem
                or "film" in dirs and re.search(r"(?:-v\d+|-(?:first|second)\d+|-before-|prior-|safe-first)",p.stem)):
            return False
        if re.fullmatch(r"(?:rough_camera|camera_conform|master_v\d+_video|uhd\d+-video|preview|video_draft|audio_draft|dialogue|voice|audio_final|video_final)",p.stem):
            return False
        return True
    return not (dirs & {"clips_draft","clips_final","media cache","adobe premiere pro video previews",
                        "adobe premiere pro audio previews","previews","verify"} or
                re.fullmatch(r"(?:preview|video_draft|audio_draft|video_final|audio_final)",p.stem))


def protected(name):
    p=PP(name.casefold())
    dirs=set(p.parts[:-1])
    if p.parts[0]=="client" or dirs & {"client info","client messages","client instructions","client brief"}:
        return "client"
    if p.parts[0]=="skills" or p.suffix==".skill" or p.name=="skill.md":
        return "tools"
    if original(name):
        return "source"
    if {"02 project files","edit"}<=dirs and ({"film","grade"}<=dirs or "short" in dirs and p.name=="cut.wav"):
        return "materials"
    if dirs & ASSETS and not dirs & EXPORTS and p.suffix not in {".zip",".7z",".rar"}:
        return "materials"
    if dirs & {"review","comments","feedback","transcripts","brief","scripts","instructions"} and p.suffix in {
            ".md",".txt",".csv",".json",".srt",".vtt",".pdf",".docx",".eml",".msg"}:
        return "notes"
    return None


def add_folders(plan):
    """Only add paths the caller chose. Do not follow file paths from client records."""
    paths=[(d,False) for d in (plan.options.get("raw_dirs") or [])]
    if plan.options.get("client_dir"):
        paths.append((plan.options["client_dir"],True))
    taken=set()
    for raw,is_client in paths:
        folder=local(raw,True)
        if plan.root and folder==plan.root/"Client" and is_client:
            continue
        if any(folder.is_relative_to(r) or r.is_relative_to(folder) for r in plan.dest_roots):
            raise ValueError("Select a separate dependency folder. Project subfolders are scanned automatically.")
        if plan.base and plan.base.is_relative_to(folder):
            raise ValueError("Do not add a folder containing the input ZIP.")
        tag="Client" if is_client else "Originals/"+folder.name
        if tag.casefold() in taken:
            raise ValueError("External recording folders must have distinct names")
        taken.add(tag.casefold())
        plan.dest_roots.append(folder)
        count=0
        for i in inventory(folder,plan.pr,plan.skipped):
            i.name=f"{tag}/{i.name}"
            plan.external[i.path]=i
            plan.add(i,"client" if is_client else "source",locked=True)
            count+=1
        if not count:
            plan.warn(f"No files found in selected folder • {tag}",True)


def validate_text(s):
    if not isinstance(s,str) or not s.strip() or s.strip().lower() in {"todo","tbd","unknown","placeholder","..."}:
        raise ValueError("A client record is empty or unfinished")
    if SENSITIVE.search(s):
        raise ValueError("A possible credential or access link was found. Store a redacted client record.")
    return s.strip()


def validate_brief(data,names,read):
    """Validate explicit facts and original text or saved source documents."""
    if not isinstance(data,dict):
        raise ValueError("Client/brief.json must contain an object")
    validate_text(json.dumps(data,ensure_ascii=False))
    client=validate_text(data.get("client"))
    project=validate_text(data.get("project"))
    def checked_list(field):
        values=data.get(field)
        if not isinstance(values,list) or not values:
            raise ValueError(f"Client/brief.json needs a nonempty {field} list")
        return values
    cited=set()
    for role in ("messages","instructions"):
        for obj in checked_list(role):
            if isinstance(obj,str):
                validate_text(obj)
            elif isinstance(obj,dict) and "file" in obj:
                dest="Client/"+clean(obj["file"])
                if dest not in names or dest in (CLIENT,CAPTURE):
                    raise ValueError(f"Missing {role} file • {dest}")
                if PP(dest).suffix.lower() not in {".md",".txt",".eml",".msg",".doc",".docx",".pdf",".json",".html",".png",".jpg",".webp",".csv"}:
                    raise ValueError(f"Unexpected {role} attachment • {dest}")
                if PP(dest).suffix.lower() in {".md",".txt",".json",".eml",".html",".csv"}:
                    validate_text(read(dest).decode("utf-8-sig"))
                cited.add(dest)
            elif isinstance(obj,dict):
                validate_text(obj.get("text"))
            else:
                raise ValueError(f"Expected text or a saved file in {role}")
    required={validate_text(s).casefold() for s in checked_list("skills")}
    available={PP(k).parent.name.casefold():k for k in names if PP(k).name.casefold()=="skill.md"}
    # handovers made before the split carry the single video-edit-pipeline skill; newer ones carry the house set
    if "video-edit-pipeline" in available:
        required.add("video-edit-pipeline")
    else:
        required.update(("edit-video", "edit-rough-cut", "edit-color-grade", "edit-storyboard",
                         "edit-broll", "edit-motion-graphics", "edit-sound"))
    for k in names:
        if k.casefold().endswith(".skill"):
            key=PP(k).stem.casefold()
            if key in required and key not in available:
                try:
                    with zipfile.ZipFile(io.BytesIO(read(k))) as archive:
                        entries=archive.infolist()
                        if (len(entries)>20000 or sum(i.file_size for i in entries)>512*1024**2
                                or any(i.flag_bits&1 or (i.external_attr>>16)&0o170000==0o120000 for i in entries)):
                            raise ValueError(f"Unsupported skill bundle • {k}")
                        paths=[clean(i.filename.rstrip("/")) for i in entries]
                        entry=next((n for n in paths if n.casefold() in {"skill.md",key+"/skill.md"}),None)
                        if not entry or not archive.read(entry).strip() or archive.testzip():
                            raise ValueError(f"Incomplete skill bundle • {k}")
                        available[key]=k
                except zipfile.BadZipFile as exc:
                    raise ValueError(f"Invalid skill bundle • {k}") from exc
    missing=required-available.keys()
    if missing:
        raise ValueError("Missing declared skill(s) • "+", ".join(sorted(missing)))
    for name in required:
        if not read(available[name]).strip():
            raise ValueError(f"Empty skill • {name}")
    for name in [*data.get("required_files",[]),*data.get("deliverables",[])]:
        if clean(name) not in names:
            raise ValueError(f"Missing declared project file • {name}")
    return dict(client=client,project=project,messages=len(data["messages"]),instructions=len(data["instructions"]),
                attachments=sorted(cited),requiredSkills=sorted(required))


def validate_inventory(records,items,aliases):
    if not isinstance(records,dict) or records.get("format")!="EditPack sources/1" or not records.get("files"):
        raise ValueError("Invalid or empty intake inventory")
    seen=set()
    for row in records["files"]:
        name=clean(row["path"])
        target=items.get(aliases.get(name,name).casefold())
        if name in seen or not target:
            raise ValueError(f"Missing or repeated original • {name}")
        seen.add(name)
        if row["size"]!=target.size or not re.fullmatch("[a-f0-9]{64}",row["sha256"]):
            raise ValueError(f"Original size or hash changed • {name}")
        if target.expected and target.expected!=row["sha256"]:
            raise ValueError(f"Original hash conflicts with inventory • {name}")
        target.expected=row["sha256"]
    return seen


def assess(plan):
    """Never infer completeness merely from the existence of a previous archive."""
    plan.client_summary={}
    plan.raw_names=set()
    plan.captured=set()
    if not plan.full:
        return
    items=plan.items
    names={i.name for i in items.values()}|set(plan.base_aliases)
    if not plan.base_raw<=names:
        plan.warn("A previously catalogued source is no longer available.",True)
    plan.raw_names.update(plan.base_raw & names)
    def get(name):
        return items[plan.base_aliases.get(name,name).casefold()]
    def read(name):
        return get(name).small()
    for name in names:
        i=get(name)
        if original(name) or i.group in {"camera","source","originals","unused"} or name in plan.originals:
            plan.raw_names.add(name)
        if name.startswith("Client/") and not i.size and name!=CAPTURE:
            plan.warn(f"Empty client document • {name}",True)
    for name in plan.originals:
        if name not in names:
            plan.warn(f"Original missing from handover • {name}",True)
    if plan.skipped.get("Links or offline files") or plan.skipped.get("Special files"):
        plan.warn("Incomplete source scan. Resolve linked or offline files before finishing.",True)
    if CAPTURE in names:
        try:
            plan.captured=validate_inventory(json.loads(read(CAPTURE)),items,plan.base_aliases)
            plan.raw_names.update(plan.captured)
        except (ValueError,KeyError,TypeError) as exc:
            plan.warn(f"Recording inventory failed • {exc}",True)
    if CLIENT not in names:
        plan.warn("Save client information, original messages, instructions and skill names in Client/brief.json.",True)
        return
    try:
        for key in names:
            if key.startswith("Client/") and key!=CAPTURE and PP(key).suffix.lower() in {
                    ".md",".txt",".csv",".json",".eml",".html",".srt",".vtt",".yaml",".yml"}:
                if SENSITIVE.search(read(key).decode("utf-8-sig","replace")):
                    raise ValueError(f"Redact a potential credential in {key} before packaging.")
        data=json.loads(read(CLIENT).decode("utf-8-sig"))
        plan.client_summary=validate_brief(data,names,read)
        for name in data.get("deliverables",[]):
            if name in plan.captured or name in data.get("originals",[]) or name in plan.originals:
                raise ValueError(f"Recording listed as a final export • {name}")
            plan.raw_names.discard(name)
            plan.locked.add(get(name).group)
        for name in data.get("originals",[]):
            if clean(name) not in names:
                raise ValueError(f"Missing client original • {name}")
            plan.raw_names.add(name)
        for name in data.get("required_files",[]):
            plan.locked.add(get(name).group)
        for name in plan.raw_names:
            plan.locked.add(get(name).group)
        if plan.raw_names and not plan.captured and not data.get("originals") and not plan.base_raw:
            raise ValueError("Record the intake with capture or list the original paths in Client/brief.json.")
        if not plan.raw_names and not data.get("no_recordings_reason"):
            raise ValueError("No original footage detected. Supply recordings or document a footage-free project.")
        if not plan.raw_names:
            validate_text(data.get("no_recordings_reason"))
        for n in plan.raw_names:
            if not get(n).size and PP(n).suffix.lower() in RECORDINGS:
                raise ValueError(f"Empty source file • {n}")
    except (ValueError,KeyError,TypeError) as exc:
        plan.warn(f"Client handover incomplete • {exc}",True)


def describe(plan):
    if not plan.full:
        return {}
    by_name={i.name:i for i in plan.items.values()}
    lookup=lambda n: by_name[plan.base_aliases.get(n,n)]
    return dict(policy=POLICY,rawFiles=len(plan.raw_names),rawBytes=sum(lookup(n).size for n in plan.raw_names),
                catalogued=len(plan.captured),intakeChecked=bool(plan.captured),clientRecord=plan.client_summary,
                clientFiles=sum(n.startswith("Client/") for n in by_name),trimDisabled=True)


def capture(root,raw_dirs=(),pr=None,dry=False,extend=False):
    """Record names, sizes and hashes, never a second copy of the media."""
    import tempfile
    from restore import guarded
    pr=pr or Progress()
    root=local(root,True)
    output=guarded(root,CAPTURE)
    if not dry:
        safe_destination(output)
    skipped=Counter()
    inputs={}
    pr.set("Cataloguing recordings",root.name)
    brief=guarded(root,CLIENT)
    finals=set()
    if brief.is_file():
        record=read_json(Item.disk(brief,CLIENT))
        finals=set(record.get("deliverables",[]))-set(record.get("originals",[]))
    for item in inventory(root,pr,skipped):
        if original(item.name) and item.name not in finals:
            inputs[item.name]=item
    folders=[root]
    for path in raw_dirs or ():
        folder=local(path,True)
        if any(folder.is_relative_to(d) or d.is_relative_to(folder) for d in folders):
            raise ValueError("Recording folders must not overlap")
        if any(folder.name.casefold()==p.name.casefold() for p in folders[1:]):
            raise ValueError("External recording folders must have distinct names")
        folders.append(folder)
        found=False
        for item in inventory(folder,pr,skipped):
            item.name=f"Originals/{folder.name}/{item.name}"
            if item.name in inputs:
                raise ValueError("Duplicate original path")
            inputs[item.name]=item
            found=True
        if not found:
            raise ValueError(f"Empty external source folder • {folder.name}")
    if skipped.get("Links or offline files") or skipped.get("Special files"):
        raise ValueError("Source inventory incomplete. Check the linked or offline files.")
    if not inputs:
        raise ValueError("No original media found. Check the root or supply --raw-dir.")
    total=sum(i.size for i in inputs.values())
    summary=dict(files=len(inputs),bytes=total,path=str(output),written=False,skipped=dict(skipped))
    previous=None
    if output.exists():
        previous=sig(output)
        was=read_json(Item.disk(output,CAPTURE))
        old=validate_inventory(was,{k.casefold():i for k,i in inputs.items()},{})
        added=set(inputs)-old
        if added and not extend and not dry:
            raise ValueError("New files found. Use capture --extend to add them. Existing records cannot be dropped.")
    if dry:
        return dict(summary,names=sorted(inputs),hashesRead=False)
    pr.set("Hashing source media",root.name,total)
    records=[]
    for name,i in sorted(inputs.items()):
        if not i.size and PP(name).suffix.casefold() in RECORDINGS:
            raise ValueError(f"Empty source • {name}")
        records.append(dict(path=name,size=i.size,sha256=i.copy(pr)))
    for i in inputs.values():
        i.check()
    doc={"format":"EditPack sources/1","files":records}
    if previous and doc==was:
        return dict(summary,verified=True)
    output.parent.mkdir(exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=output.parent,prefix=".sources-",suffix=".partial")
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as stream:
            json.dump(doc,stream,indent=2,ensure_ascii=False)
            stream.flush()
            os.fsync(stream.fileno())
        if previous:
            if sig(output)!=previous:
                raise ValueError("The intake inventory changed. No replacement made.")
            os.replace(tmp,output)
        elif os.name=="nt":
            os.rename(tmp,output)
        else:
            os.link(tmp,output)
    finally:
        Path(tmp).unlink(missing_ok=True)
    return dict(summary,written=True,verified=True)


def validate_archive(items,aliases,z,manifest):
    coverage=manifest.get("coverage",{})
    if not coverage:
        return {}
    if coverage.get("policy")!=POLICY or manifest.get("trim") or manifest.get("handles") is not None:
        raise ValueError("Invalid or trimmed full-source handover")
    names=set(items)|set(aliases)
    by_name={k.casefold():i for k,i in items.items()}
    def get(n):
        if n not in names:
            raise ValueError(f"Missing handover file • {n}")
        return items[aliases.get(n,n)]
    def read(n):
        return get(n).small(z)
    brief=json.loads(read(CLIENT).decode("utf-8-sig"))
    summary=validate_brief(brief,names,read)
    if summary!=coverage.get("clientRecord"):
        raise ValueError("Client record differs from handover index")
    originals=set(manifest.get("originals",[]))
    if len(originals)!=coverage.get("rawFiles") or sum(get(n).size for n in originals)!=coverage.get("rawBytes"):
        raise ValueError("Original file totals differ from handover index")
    expected=({n for n in names if original(n)}-set(brief.get("deliverables",[])))|set(brief.get("originals",[]))
    if CAPTURE in names:
        captured=validate_inventory(json.loads(read(CAPTURE)),by_name,aliases)
        expected.update(captured)
    if not expected<=originals or not originals and not brief.get("no_recordings_reason"):
        raise ValueError("Source coverage is incomplete")
    if "originals.json" in items and "cache-index.json" in items:
        for name,(size,digest) in json.loads(read("originals.json")).items():
            if name not in originals or get(name).size!=size or get(name).expected!=digest:
                raise ValueError(f"Original catalog mismatch • {name}")
    for n in originals:
        if manifest.get("inputs",{}).get(n)!=get(n).expected and not (n in aliases and n not in manifest.get("inputs",{})):
            raise ValueError(f"Original bytes changed • {n}")
    return coverage

