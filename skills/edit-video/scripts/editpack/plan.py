"""Plan portable edits without running code from the project."""
import os
import fnmatch
import zipfile
import re
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath as PP
from storage import Item, Progress, local, inventory, archive_entries, check_index, read_json, sig, hidden_reason
from restore import clean, META, manifest_map
from handover import add_folders, protected, assess, describe, POLICY, CAPTURE, CLIENT

MOVIE = set(".mp4 .mkv .mov .mxf .avi .webm .mts .m4v .r3d .braw .mpg .m2ts".split())
MEDIA = MOVIE | set(".wav .mp3 .flac .m4a .aif .aiff .aac .ogg .opus .wma".split())
NOTES = set(".txt .md .pdf .srt .vtt .docx .xlsx .doc .rtf .csv .ass .tsv .odt".split())
ART = set(".png .jpg .jpeg .tiff .exr .npy .gif .ai .psd .svg .webp .otf .ttf .woff .woff2 .cube .lut .mogrt .aep .pack".split())
CODE = set(".py .pyw .cjs .js .mjs .ts .svelte .jsx .tsx .css .html .json .yaml .yml .lua .xml .toml .frag .vert .h .c .cpp .dll .bat .cmd .ps1 .sh .prproj .drp .fcpxml .edl .resolve .blend .exe .config .ini .rs".split())
GROUPS = {
    "client": ("Client records", "Messages, instructions, decisions, approvals and references"),
    "source": ("Full source media", "Every take including unused footage, audio, screen recordings and card files"),
    "materials": ("Original assets", "Original graphics, stock, metadata and design elements"),
    "edit": ("Project & timelines", "Code, cuts, grade and settings"),
    "layers": ("Graphics & audio", "Layers, masks, clips, mixes, effects and LUTs"),
    "tools": ("Skills & tools", "Editing guides, libraries and runtime"),
    "camera": ("Timeline sources", "Original files required by the edit"),
    "notes": ("Notes & captions", "Review comments, scripts and cue sheets"),
    "originals": ("Other recordings", "Camera, screen, mic and reference files"),
    "masters": ("Final exports", "Finished videos for delivery and patches"),
    "delivery": ("Declared finals", "One delivery path per requested output"),
    "stock": ("Source assets", "Original stock, music, images and design files"),
    "extras": ("Added folders & files", "Dependencies you selected"),
    "declared": ("Required media", "Used media selected by the editor"),
    "unused": ("Other takes", "Footage outside the selected timeline"),
    "otherdocs": ("Other documents", "Additional notes, logs and cue sheets"),
    "history": ("Earlier versions", "Older exports, renders and revisions"),
    "cache": ("Working files", "Preview files and temporary renders"),
    "other": ("Other files", "Unclassified source files"),
}
EDIT = "05-edit/02 Project files/edit/"
OWN_SKILL = Path(__file__).resolve().parents[2]
# the house workflow: the entry skill and its six stage skills, packed together into every handover
HOUSE_SKILLS = ("edit-video", "edit-rough-cut", "edit-color-grade", "edit-storyboard",
                "edit-broll", "edit-motion-graphics", "edit-sound")


def house_skill(name):
    """Installed folder of one house skill: next to this one first, then Codex, Claude and Gemini."""
    for base in (OWN_SKILL.parent, Path.home()/".codex"/"skills", Path.home()/".claude"/"skills",
                 Path.home()/".gemini"/"skills"):
        if (base/name/"SKILL.md").is_file():
            return (base/name).resolve()
    return None


def group_for(name, packed=False):
    p=PP(name.lower())
    parts=set(p.parts)
    ext=p.suffix
    if p.parts[0] in {"tools","skills"} or p.name=="skill.md" or ext==".skill":
        return "tools"
    if p.parts[0]=="masters" or "03 export" in parts and ext in MEDIA:
        return "masters"
    if not packed:
        if {"02 project files","edit"}<=parts and ext in MEDIA:
            if "clips" in parts and re.fullmatch(r"\d+_\d+_\d+",p.stem):
                return "cache"
            if "analysis" in parts and re.fullmatch(r"match\d+|testgl",p.stem):
                return "cache"
            if ("short" in parts and re.fullmatch(r"(?:camera_\d+_\d+|picture(?:_v\d+)?)",p.stem)
                    or "review" in parts and "rough" in p.stem
                    or "film" in parts and re.search(r"(?:-v\d+|-(?:first|second)\d+|-before-|prior-|safe-first)",p.stem)):
                return "history"
        if parts & {"revisions","old","backups","auto-save","adobe premiere pro auto-save","_archive"}:
            return "history"
        if parts & {"verify","clips_draft","clips_final","cache","previews","media cache","tmp","temp",
                    "adobe premiere pro video previews","adobe premiere pro audio previews"} or ext in {".pek",".cfa"}:
            return "cache"
        if ext in MEDIA and re.match(r"^(?:rough_camera|camera_conform|master_v\d+_video|uhd\d+-video|preview|video_draft|audio_draft)$",p.stem):
            return "history"
    if ext in NOTES or "review" in parts and ext==".json":
        return "notes"
    if packed:
        if len(p.parts)==1 and ext in MEDIA:
            return "camera"
        return "layers" if ext in ART|MEDIA or p.parts[0] in {"packed","resources"} else "edit"
    if parts & {"raw","01 raw","footage","recordings","rushes","01 a-roll"} and ext in MEDIA:
        return "originals"
    if parts & {"01 assets","assets","envato","b-roll","02 b-roll","stock"} and ext in ART|MEDIA:
        return "stock"
    if ext in MEDIA and len(p.parts)==1:
        return "originals"
    if ext in ART|MEDIA:
        return "layers"
    return "edit" if ext in CODE else "other"


def simple_edl(doc):
    return (isinstance(doc,dict) and doc.get("version")==1 and isinstance(doc.get("sources"),dict)
            and isinstance(doc.get("ranges"),list) and bool(doc["ranges"]) and
            all(isinstance(r,dict) and {"source","start","end"} <= r.keys() for r in doc["ranges"]))


def signature(doc):
    data=dict(doc)
    for k in ("camera","wav"):
        if isinstance(data.get(k),str):
            data[k]=PP(data[k].replace("\\","/")).name
    if isinstance(data.get("sources"),dict):
        data["sources"]={k:PP(str(v).replace("\\","/")).name for k,v in data["sources"].items()}
    return data


def summarize(groups):
    return [dict(id=k,label=label,description=desc,files=len(groups[k]),size=sum(i.size for i in groups[k]),
                 packed=sum(i.packed if i.packed is not None else i.size for i in groups[k]),
                 largest=[dict(name=i.name,size=i.size) for i in sorted(groups[k],key=lambda x:-x.size)[:5]])
            for k,(label,desc) in GROUPS.items() if groups.get(k)]


class Plan:
    def __init__(self, options, progress=None):
        self.options=options.copy()
        self.full=bool(options.get("op") in {"finish","pack","scan"} and not options.get("compact"))
        self.base_policy=None
        self.base_raw=set()
        self.pr=progress or Progress()
        self.pr.set("Reading project", "Inventory")
        self.root=local(options["root"],True) if options.get("root") else None
        self.base=local(options["base"]) if options.get("base") else None
        if not self.root and not self.base:
            raise ValueError("Select a project folder or a handover ZIP")
        self.items={}
        self.groups=defaultdict(list)
        self.default=set()
        self.locked=set()
        self.issues=[]
        self.skipped=Counter()
        self.timelines=[]
        self.rewrite={}
        self.inputs=[]
        self.external={}
        self.base_size=0
        self.base_count=0
        self.base_stamp=None
        self.base_names=set()
        self.base_aliases={}
        self.known=False
        self.originals={}
        self.notes=[]
        self.newer=[]
        self.omitted=Counter()
        self.source_bytes=0
        self.source_count=0
        self.dest_roots=[self.root] if self.root else []
        if self.base:
            self.load_base()
        add_folders(self)
        self.extra()
        if self.root:
            if self.base:
                self.supplement()
            else:
                self.folder()
        if not self.items:
            raise ValueError("No packageable files found")
        if self.known:
            self.notes.append("The ZIP supplies the edit. Scripts or layers changed on disk are not merged.")
        if self.skipped.get("Links or offline files"):
            self.warn("Links and offline files were skipped. Check that your assets are local.")
        self.skill_names=sorted({PP(i.name).parent.name for i in self.items.values() if PP(i.name).name.lower()=="skill.md"}|
                                {PP(i.name).stem for i in self.items.values() if i.name.lower().endswith(".skill")})
        assess(self)
        self.choose(options["groups"] if options.get("groups") is not None else self.default)
        self.pr.poll()

    def warn(self,s,blocking=False):
        msg=dict(text=str(s),blocking=blocking)
        if msg not in self.issues:
            self.issues.append(msg)

    def add(self,i,group,default=True,locked=False):
        clean(i.name)
        key=i.name.casefold()
        if key.split("/")[0]==META.casefold():
            raise ValueError("The reserved _EditPack folder is present. Select the original project or its ZIP.")
        if key in self.items or i.name in self.base_aliases:
            raise ValueError(f"Two inputs map to the same path • {i.name}")
        self.items[key]=i
        i.group=group
        self.groups[group].append(i)
        if default or locked:
            self.default.add(group)
        if locked:
            self.locked.add(group)

    def load_base(self):
        self.pr.set("Reading ZIP index",self.base.name)
        self.base_stamp=sig(self.base)
        self.base_size=self.base_stamp[2]
        with zipfile.ZipFile(self.base) as z:
            src,self.prefix=archive_entries(self.base,z,self.pr)
            self.base_aliases=check_index(src,z)
            if META+"/manifest.json" in src:
                import json
                manifest=json.loads(src[META+"/manifest.json"].small(z,limit=128*1024**2))
                self.base_policy=manifest.get("coverage",{}).get("policy")
                self.base_raw=set(manifest.get("originals",[]))
                if self.full and any(x.get("parts") for x in manifest.get("trim",[])):
                    self.warn("The previous handover contains trimmed clips. Finish from the original project with the complete recordings.",True)
            self.known={"originals.json","cache-index.json","render.py","run.cmd"} <= src.keys()
            if self.known:
                self.originals=read_json(src["originals.json"],z)
                self.source_required=next((k for k in self.originals if k.endswith("3380.MP4")),None)
                for req in ("cache.py","Tools/python/python.exe",EDIT+"edl.json",EDIT+"uhd5.py"):
                    if req not in src:
                        self.warn(f"Missing required file in base • {req}", True)
            for name,i in src.items():
                if name.split("/")[0].casefold()==META.casefold():
                    continue
                if any(hidden_reason(x)=="Local settings and credentials" for x in name.split("/")):
                    self.warn(f"Private settings in base • {name}. Review before sharing.")
                group=group_for(name,True)
                if self.full:
                    group=protected(name) or group
                self.add(i,group,locked=True)
                self.base_names.add(name.casefold())
                if PP(name).name.lower()=="edl.json":
                    doc=read_json(i,z)
                    self.timelines.append(dict(name=name,doc=doc, count=len(doc.get("ranges",[])) if isinstance(doc,dict) else 0))
            self.base_count=len(self.items)
        if not self.known:
            self.notes.append("Every existing ZIP entry is kept. Only explicitly chosen files are added.")
        if self.known and not self.root and self.source_required and self.source_required not in src:
            self.warn("This handover needs the camera original for the long edit. Add the recordings folder.")

    def extra(self):
        paths=list(self.options.get("extra") or [])
        if self.options.get("skill") or self.full:
            for name in HOUSE_SKILLS:
                if f"skills/{name}/skill.md" in self.items or (
                        self.root and (self.root/"Skills"/name/"SKILL.md").is_file()):
                    continue
                found=house_skill(name)
                if found:
                    paths.append(str(found))
                else:
                    self.warn(f"The local {name} skill was not found.",True)
        for raw in dict.fromkeys(paths):
            d=local(raw, Path(raw).is_dir())
            if self.root and d.is_relative_to(self.root):
                raise ValueError("Added paths should be outside the project folder.")
            if d.is_dir():
                if self.root and self.root.is_relative_to(d):
                    raise ValueError("Select a specific asset folder, not a parent of the project.")
                self.dest_roots.append(d)
                skill=(d/"SKILL.md").is_file()
                tag="Skills" if skill else "Extras"
                for i in inventory(d,self.pr,self.skipped):
                    i.name=f"{tag}/{d.name}/{i.name}"
                    self.external[i.path]=i
                    self.add(i,"tools" if skill else "extras",locked=True)
            else:
                if hidden_reason(d.name):
                    raise ValueError("Private or temporary file cannot be added")
                i=Item.disk(d,"Extras/"+d.name)
                self.external[i.path]=i
                self.add(i,"extras",locked=True)

    def source(self):
        for i in inventory(self.root,self.pr,self.skipped):
            if i.path==self.base:
                continue
            self.source_count+=1
            self.source_bytes+=i.size
            yield i

    def supplement(self):
        lookup={k.lower():k for k in self.originals}
        wanted={PP(i.name).stem.lower() for i in self.groups["notes"] if i.member and i.name.lower().endswith(".srt") and "03 Export/" in i.name}
        docs={PP(i.name).name.lower() for i in self.groups["notes"] if i.member}
        timelines={t["name"].lower():t for t in self.timelines}
        finals={}
        roots=set()
        newest=self.base_stamp[3]+2_000_000_000
        self.pr.set("Checking source folder",self.root.name)
        for i in self.source():
            n=i.name
            p=PP(n)
            lower=n.casefold()
            ext=p.suffix.lower()
            at_root=len(p.parts)==1
            if lower in timelines and signature(read_json(i))!=signature(timelines[lower]["doc"]):
                self.warn(f"Different timelines in the folder and ZIP • {n}. Choose the correct base.",True)
            if lower in lookup:
                key=lookup[lower]
                roots.add(key)
                size,sha=self.originals[key]
                if size!=i.size:
                    self.warn(f"Wrong size for original media • {n}",True)
                if lower not in self.base_names:
                    i.expected=sha
                    self.add(i,"camera" if key==self.source_required else "originals",
                             default=self.full or key==self.source_required,locked=self.full or key==self.source_required)
                else:
                    self.omitted["Already in base by path"]+=i.size
                continue
            if lower in self.base_names or n in self.base_aliases:
                if self.full and protected(n) and lower in self.items and self.items[lower].size!=i.size:
                    self.warn(f"Local source or client file differs from the base • {n}. Use the current project.",True)
                if i.mark[3]>newest and len(self.newer)<40:
                    self.newer.append(n)
                self.omitted["Already in base by path"]+=i.size
                continue
            if self.known and ext==".mp4" and p.stem.lower() in wanted:
                prev=finals.get(p.name.lower())
                if prev and prev.size!=i.size:
                    self.warn(f"Two final exports have different sizes • {p.name}",True)
                if not prev or at_root:
                    finals[p.name.lower()]=i
                if prev:
                    self.omitted["Repeated export paths"]+=prev.size
                continue
            if self.full and protected(n):
                self.add(i,protected(n),locked=True)
            elif self.known:
                if n.startswith("05-edit/01 Assets/") and ext in MEDIA | ART:
                    self.add(i,"stock",False)
                elif ext in NOTES and p.name.lower() not in docs:
                    self.add(i,"otherdocs",False)
                elif at_root and ext in MEDIA:
                    self.add(i,"unused",False)
                else:
                    self.omitted["Outside the portable edit"]+=i.size
            elif p.suffix.lower() not in {".zip",".7z",".rar"}:
                self.add(i,"other",False)
            else:
                self.omitted["Archives"]+=i.size
        for i in finals.values():
            i.name="Masters/"+PP(i.name).name
            if i.name.casefold() not in self.items:
                self.add(i,"masters",self.full)
        if self.newer:
            self.warn(f"Local changes after the ZIP date include {self.newer[0]}. Check which edit you want.")
        if self.known and not roots:
            self.warn("No matching original recordings in this folder. Check the selected project.",True)
        if self.known and self.source_required and self.source_required.casefold() not in self.items:
            self.warn(f"Missing original camera • {self.source_required}",True)
        if self.known and wanted:
            missing=wanted-{PP(i.name).stem.lower() for i in self.groups["masters"]}
            if missing:
                self.warn(f"{len(missing)} expected final export(s) could not be located. Rendering is still available.")

    def folder(self):
        self.pr.set("Reading project files",self.root.name)
        inputs={i.path:i for i in self.source()}
        declared_finals=set()
        brief=inputs.get(self.root/CLIENT) or self.items.get(CLIENT.casefold())
        if self.full and brief:
            content=read_json(brief)
            if isinstance(content,dict) and isinstance(content.get("deliverables"),list):
                declared_finals={clean(x) for x in content["deliverables"]}
        prior=inputs.get(self.root/META/"manifest.json")
        if prior:
            import json
            records,aliases=manifest_map(json.loads(prior.small(limit=128*1024**2)))
            for name in aliases:
                if self.root/name not in inputs:
                    self.warn(f"Missing restored path • {name}. Run the original restore helper first.",True)
            if self.full and any(x.get("parts") for x in json.loads(prior.small(limit=128*1024**2)).get("trim",[])):
                self.warn("This edit came from trimmed media. Use the untrimmed original project.",True)
            for filename in ("manifest.json","restore.py","Start.cmd","README.md"):
                inputs.pop(self.root/META/filename,None)
        rule=inputs.get(self.root/".editpack.json")
        config=read_json(rule) if rule else {}
        if not isinstance(config,dict) or set(config)-{"include","exclude","required","used"} or not all(
                isinstance(v,list) and all(isinstance(x,str) for x in v) for v in config.values()):
            raise ValueError("Use arrays named include, exclude, used and required in .editpack.json")
        for key in ("include","exclude","required","used"):
            config.setdefault(key,[]).extend(self.options.get("rules",{}).get(key,[]))
        def match(n, key):
            return any(fnmatch.fnmatchcase(n.lower(),x.lower()) for x in config.get(key,[]))
        for pat in config["required"]+config["used"]:
            if not any(fnmatch.fnmatchcase(i.name.lower(),pat.lower()) for i in inputs.values()):
                self.warn(f"Required input was not found • {pat}", True)
        required=set()
        referenced=set()
        eligible=defaultdict(list)
        other_refs=set()
        active=[i for i in inputs.values() if PP(i.name).name.lower()=="edl.json" and group_for(i.name) not in {"history","cache"}
                and not match(i.name,"exclude")]
        for i in active:
            doc=read_json(i)
            if not isinstance(doc,dict):
                self.warn(f"Unknown timeline format • {i.name}",True)
                continue
            simple=simple_edl(doc)
            if not simple:
                self.warn(f"Custom timeline • {i.name}. Preserve full source timing and check scripted dependencies.")
            required.add(i.path)
            timeline=dict(name=i.name,doc=doc,count=len(doc.get("ranges",[])),map={},simple=simple)
            self.timelines.append(timeline)
            srcs=doc.get("sources",{})
            if not isinstance(srcs,dict):
                srcs={}
            refs=list(srcs.items())+[(k,doc[k]) for k in ("camera","wav") if k in doc and k not in srcs]
            for key,val in refs:
                if not isinstance(val,str):
                    self.warn(f"Unsupported source • {key} in {i.name}",True)
                    continue
                target=self.resolve(i,val,inputs)
                if not target:
                    self.warn(f"Missing or external source • {val}. Add it explicitly.",True)
                    continue
                required.add(target.path)
                referenced.add(target.path)
                timeline["map"][key]=target.name
                if simple and key in srcs and not doc.get("overlays") and not any(k in doc for k in ("camera","wav")):
                    eligible[target.name].append((i.name,key))
                else:
                    other_refs.add(target.name)
            if simple:
                for row in doc["ranges"]:
                    if row["source"] not in srcs or not 0<=float(row["start"])<float(row["end"])<1e8:
                        self.warn(f"Invalid range in {i.name}",True)
                self.rewrite[i.name]=timeline
        if any(i.name.lower().endswith(".prproj") for i in inputs.values()):
            self.warn("Premiere files are included as files only. Use OpenPack for native sequence dependencies.")
        if self.root.joinpath(EDIT+"uhd5.py") in inputs and self.root/"run.cmd" not in inputs:
            self.warn("Custom 4K renderer found. Check the runtime, external media, LUTs and masks before moving this edit.")
        for i in inputs.values():
            group=group_for(i.name)
            ext=PP(i.name).suffix.lower()
            keep=protected(i.name) if self.full else None
            if i.name in declared_finals:
                if match(i.name,"exclude"):
                    self.warn(f"Declared final cannot be skipped • {i.name}",True)
                self.add(i,"delivery",locked=True)
            elif keep:
                if match(i.name,"exclude"):
                    self.warn(f"Protected source or client data cannot be skipped • {i.name}",True)
                self.add(i,keep,locked=True)
            elif i.path in required or match(i.name,"required") or match(i.name,"include") or match(i.name,"used"):
                if match(i.name,"exclude"):
                    self.warn(f"An excluded file is required by a timeline • {i.name}",True)
                target="camera" if i.path in referenced else ("declared" if ext in MEDIA|ART else "edit")
                self.add(i,target,locked=True)
            elif declared_finals and group=="masters":
                self.omitted["Outside the declared final exports"]+=i.size
            elif match(i.name,"exclude") or (ext in {".zip",".7z",".rar"} and not match(i.name,"include")):
                self.omitted["Excluded by rules or nested archives"]+=i.size
            elif config["used"] and ext in MEDIA|ART:
                self.omitted["Outside the used media list"]+=i.size
            else:
                if group=="originals" and referenced and all(t["simple"] for t in self.timelines):
                    group="unused"
                self.add(i,group,default=group not in {"history","cache"},locked=group=="edit")
        self.inspect_refs(inputs,other_refs)
        for name,refs in eligible.items():
            if not self.full and name not in other_refs and len(refs)==1 and self.items[name.casefold()].group=="camera":
                timeline=self.rewrite[refs[0][0]]
                rows=[r for r in timeline["doc"]["ranges"] if r["source"]==refs[0][1]]
                if rows and all(not set(r)&{"frame","frames","speed","rate","screen","retime","reverse"} for r in rows):
                    self.inputs.append((name,timeline,refs[0][1]))
        if not active:
            self.notes.append("Folder mode keeps files by category. No supported EDL to trace used time ranges.")
        self.notes.append("Scripts can build paths at runtime. Add any external libraries, fonts or LUTs they need.")
        if self.rewrite:
            self.notes.append("Run the editor from the directory containing edl.json. Supported EDL paths are made relative.")

    def inspect_refs(self,inputs,other_refs):
        from urllib.parse import unquote
        quoted=re.compile(r"""["']([^"'\n\r\x00<>|*?]{1,300}?\.[a-zA-Z0-9]{2,5})["']""")
        absolute=re.compile(r'(?i)(?:[a-z]:[\\/]|/(?:Users|home|Volumes)/)[^"\n\r\x00<>|*?]{1,250}?\.(?:mp4|mov|mxf|wav|mp3|m4a|webm|cube|npy|jpg|jpeg|png|ttf|woff2?|svg|otf|aep|psd|srt|ai)\b')
        localref=re.compile(r"""(?:\b(?:src|poster|href)\s*=\s*["']|url\(\s*["']?)([^"')\n?#]+)""",re.I)
        missing=set()
        for i in self.items.values():
            if i.group not in {"edit","notes"} or i.name==".editpack.json" or i.name in self.rewrite or i.size>2_000_000:
                continue
            ext=PP(i.name).suffix.lower()
            if ext not in {".html",".css",".py",".js",".mjs",".cjs",".json",".jsx",".ts",".tsx"}:
                continue
            data=i.small().decode("utf-8-sig","ignore")
            strings=[x.replace("\\\\","\\") for x in absolute.findall(data)]
            # Keep sources used outside the EDL at their original timebase. Treat
            # a relative literal as a dependency only when it resolves locally.
            for value in quoted.findall(data):
                value=value.replace("\\\\","\\")
                if (PP(value).suffix.lower() in MEDIA|ART and not Path(value).is_absolute()
                        and self.resolve(i,value,inputs)):
                    strings.append(value)
            if ext in {".css",".html"}:
                strings.extend(unquote(x) for x in localref.findall(data) if not x.startswith(("//","http:","https:","data:","mailto:","javascript:")) and PP(x).suffix.lower() in MEDIA|ART|{".css",".js",".html"})
            for v in strings:
                t=self.resolve(i,v,inputs)
                if t and t.name.casefold() in self.items:
                    other_refs.add(t.name)
                    if t.group in {"history","cache"} and self.full:
                        if len(missing)<50:
                            missing.add(f"Check generated dependency • {i.name} → {t.name}")
                        continue
                    self.default.add(t.group)
                    self.locked.add(t.group)
                    if Path(v).is_absolute():
                        missing.add(f"{i.name} uses an absolute path to {PP(t.name).name}")
                elif t and t.name.casefold() not in self.items and group_for(t.name)=="masters":
                    if len(missing)<50:
                        missing.add(f"Check historical export reference • {i.name} → {t.name}")
                elif t and t.name.casefold() not in self.items:
                    self.warn(f"Referenced file excluded by media rules • {t.name}",True)
                elif len(missing)<50:
                    missing.add(f"{i.name} → {v[:200]}")
        if missing:
            self.warn("Some static paths need review before moving the edit. They may be historical references.")
            self.notes.extend(sorted(missing)[:50])

    def resolve(self,i,v,inputs):
        if not v or v.startswith(("\\\\","//")):
            return None
        raw=Path(v.replace("\\","/"))
        for d in (i.path.parent,self.root):
            p=Path(os.path.abspath(d/raw))
            if p in inputs:
                return inputs[p]
            if p in self.external:
                return self.external[p]
        return None

    def choose(self,groups,omit=()):
        self.selected=set(groups)|self.locked
        if self.selected - set(GROUPS):
            raise ValueError("Unknown package category")
        self.omit=set(omit)
        for n in self.omit:
            if n.casefold() not in self.items or self.items[n.casefold()].group in self.locked:
                raise ValueError(f"Cannot omit a required or unknown file • {n}")
        self.files=[i for i in self.items.values() if i.group in self.selected and i.name not in self.omit]
        self.reuse=bool(self.base) and len(self.files)==self.base_count
        if self.full:
            retained={i.name for i in self.files}|self.base_aliases.keys()
            dropped=self.raw_names-retained
            if dropped:
                raise ValueError(f"Cannot omit original media • {sorted(dropped)[0]}")
            if self.base_policy!=POLICY:
                self.reuse=False
        self.total=sum(i.size for i in self.files)
        return self

    def summary(self):
        return dict(root=str(self.root or ""),base=str(self.base or ""),baseSize=self.base_size,known=self.known,coverage=describe(self),
                    sourceBytes=self.source_bytes, sourceCount=self.source_count, selected=sorted(self.selected),
                    locked=sorted(self.locked),groups=summarize(self.groups), skipped=dict(self.skipped),omitted=dict(self.omitted),
                    skills=self.skill_names, timelines=[dict(name=t["name"],cuts=t["count"]) for t in self.timelines],
                    trim=[n for n,t,k in self.inputs],notes=self.notes, issues=self.issues,
                    files=len(self.files),bytes=self.total,reuse=self.reuse,baseCount=self.base_count,
                    warnings=sum(not i["blocking"] for i in self.issues),ready=bool(self.files) and not any(i["blocking"] for i in self.issues))

