"""A repeatable last step for the edit-video workflow. No project code is executed."""
import json
import os
import re
import zipfile
from contextlib import nullcontext
from pathlib import Path

from storage import Progress, local, sig, verify, archive_entries
from restore import META
from plan import Plan
from pack import build, prepare, project_id
from handover import safe_destination, POLICY


def default_output(plan):
    if plan.reuse:
        return plan.base
    name=(plan.root.name if plan.root else plan.base.stem)+" - EditPack.zip"
    if plan.root:
        for d in [plan.root/"03 Export",plan.root/"05-edit"/"03 Export"]:
            if d.is_dir() and d.resolve().is_relative_to(plan.root):
                return d/name
    return (plan.root or plan.base).parent/name


def prior_output(plan,out):
    """Look only in this project's known delivery locations, including a renamed ZIP."""
    folders={out.parent,default_output(plan).parent}
    if plan.root:
        folders.update([plan.root.parent,plan.root/"03 Export",plan.root/"05-edit"/"03 Export"])
    if plan.base:
        folders.add(plan.base.parent)
    key=project_id(plan)
    found=set()
    for parent in folders:
        if not parent.is_dir():
            continue
        for p in parent.glob("*.zip"):
            if p==plan.base or not p.is_file() or p.is_symlink():
                continue
            try:
                with zipfile.ZipFile(p) as z:
                    rec=z.getinfo("Edit/"+META+"/manifest.json")
                    if rec.file_size<=128*1024**2 and json.loads(z.read(rec)).get("projectId")==key:
                        found.add(p.resolve())
            except (KeyError, ValueError, OSError, zipfile.BadZipFile, RuntimeError, AttributeError):
                continue
    if len(found)>1:
        raise ValueError("Multiple managed packages exist. Compare them before packing again.")
    return next(iter(found),None)


def review_existing(path,plan,handles,pr):
    """Check source hashes as well as ZIP integrity. No trust in names, sizes or dates."""
    mark=sig(path)
    with zipfile.ZipFile(path) as z:
        items,_=archive_entries(path,z,pr)
        mf=items.get(META+"/manifest.json")
        if not mf:
            raise ValueError("Existing file is not an EditPack output. Preserve it and check its contents.")
        report=json.loads(mf.small(z,limit=128*1024**2))
        if report.get("format")!="EditPack/1" or report.get("projectId")!=project_id(plan):
            raise ValueError("This file belongs to a different project. It will not be replaced.")
        before=report["inputs"]
    if mark!=sig(path):
        raise ValueError("Output changed during preflight")
    names={i.name for i in plan.files}
    removed=sorted(set(before)-names)
    added=sorted(names-set(before))
    changed=[]
    pr.set("Comparing with existing package",path.name,plan.total)
    with (zipfile.ZipFile(plan.base) if plan.base else nullcontext()) as base:
        for i in plan.files:
            sha=i.copy(pr,base)
            if i.name in before and sha!=before[i.name]:
                changed.append(i.name)
    if plan.base and sig(plan.base)!=plan.base_stamp:
        raise ValueError("Input archive changed during comparison")
    diff=dict(changed=changed,removed=removed,added=added,settingsChanged=report.get("handles")!=handles or
        report.get("coverage",{}).get("policy")!=POLICY or set(report.get("originals",[]))!=plan.raw_names)
    if mark!=sig(path):
        raise ValueError("Output changed during comparison")
    return mark,diff


def configure(options,pr):
    opts=dict(options)
    finish=opts.get("op")=="finish"
    if finish:
        opts["skill"]=True
        if opts.get("compact") or opts.get("handles") is not None:
            raise ValueError("A final handover always preserves complete recordings. Trim only a separate working copy.")
    plan=Plan(opts,pr)
    exclude=set(opts.get("exclude",[]))
    include=set(opts.get("include",[]))
    if exclude & plan.locked:
        raise ValueError("Required dependencies cannot be excluded")
    if (include|exclude)-{k for k,v in plan.groups.items() if v}:
        raise ValueError("A group is unknown or empty. Check the group IDs with scan.")
    groups=plan.default.copy()
    if finish:
        if not plan.base and any(not t["simple"] for t in plan.timelines):
            plan.warn("Custom edit detected. Review script dependencies and select the active media before finishing.")
    plan.choose((groups|include)-exclude,opts.get("omit",[]))
    if finish and not plan.base:
        variants={}
        for i in plan.files:
            if i.group=="masters":
                key=re.sub(r"(?i)(?:^|(?<=[ \-_]))v\d+(?=[ ._\-])","v#",i.name.lower())
                if key in variants:
                    plan.warn(f"Multiple export versions • {variants[key]} and {i.name}. Select the finals explicitly.")
                variants[key]=i.name
    return plan


def finish(options,pr=None):
    pr=pr or Progress()
    plan=configure(dict(options,op="finish"),pr)
    handles=None
    requested=options.get("output")
    out=default_output(plan) if plan.reuse or not requested else Path(requested).expanduser().absolute()
    if not plan.reuse:
        safe_destination(out)
    if out.suffix.lower()!=".zip":
        raise ValueError("Output must have a .zip extension")
    summary=plan.summary()
    if not options.get("reviewed") and summary["warnings"]:
        summary["ready"]=False
        summary["hold"]="Review flagged dependencies before using --reviewed. Missing required files must be fixed."
    if not plan.base and not plan.timelines and not any(plan.groups[g] for g in ("edit","masters","layers","camera","declared","delivery","source")):
        summary["ready"]=False
        summary["hold"]="No editing project detected. Check the selected folder."
    if plan.base and not plan.known and plan.root:
        summary["ready"]=False
        summary["hold"]="Generic base merges need explicit group selection via pack. No implicit folder override."
    if plan.base and not plan.reuse and not requested:
        summary["ready"]=False
        summary["hold"]="The old archive does not cover this handover. Review the missing sources and choose one destination on the project drive."
    if not plan.reuse:
        prior=prior_output(plan,out)
        if prior and prior!=out:
            if requested:
                raise ValueError(f"An EditPack handover already exists at {prior}. Use it instead of creating another copy.")
            out=safe_destination(prior)
    existing=out.exists() and not plan.reuse
    summary.update(target=str(out),handles=handles,existing=existing)
    if out.parent.is_dir() and not plan.reuse:
        import shutil
        free=shutil.disk_usage(out.parent).free
        estimate=plan.total+plan.total//100+len(plan.files)*2048+32*1024**2
        summary.update(freeBytes=free,spaceBudget=estimate)
        if not existing and free<estimate:
            summary["ready"]=False
            summary["spaceHold"]="Preflight exceeds the available space before deduplication. Reduce generated files or choose another project drive."
    if existing and (plan.base==out or any(not i.member and i.path==out for i in plan.files)):
        raise ValueError("The output must never replace one of its inputs.")
    if summary["ready"] and not existing:
        _,summary["spaceBudget"]=prepare(plan,out,handles)
    if options.get("dry_run") or not summary["ready"]:
        return dict(summary,created=False,dryRun=bool(options.get("dry_run")))
    if existing:
        out=local(out)
        mark,diff=review_existing(out,plan,handles,pr)
        if not any(diff.values()):
            result=verify(out,pr)
            if mark!=sig(out):
                raise ValueError("The existing ZIP changed during verification.")
            return dict(result,reused=True,created=False,inputsMatched=True)
        if not options.get("refresh") or (diff["removed"] and not options.get("allow_removed")):
            return dict(ready=False,created=False,target=str(out),
                        hold="Review the changes before refreshing the same package. No extra copy was made.",
                        changes={k:(v[:40] if isinstance(v,list) else v) for k,v in diff.items()},
                        counts={k:len(v) for k,v in diff.items() if isinstance(v,list)})
        if out.stat().st_nlink>1:
            raise ValueError("Output has linked copies. Review those paths first.")
        verify(out,pr)
        return dict(build(plan,out,handles,pr,mark),refreshed=True)
    return build(plan,out,handles,pr)
