"""Compare logical contents of one folder/ZIP with independent keep locations."""
import os
import zipfile
from pathlib import Path
from collections import defaultdict,Counter
from contextlib import ExitStack
from storage import local, sig, check_index, archive_entries, inventory, Progress


class Location:
    def __init__(self,path,stack,pr):
        self.path=local(path,Path(path).is_dir())
        self.zip=None
        self.skipped=Counter()
        self.stamp=None
        self.aliases={}
        if self.path.is_dir():
            self.entries=list(inventory(self.path,pr,self.skipped))
            self.size=sum(i.size for i in self.entries)
        else:
            self.stamp=sig(self.path)
            self.zip=stack.enter_context(zipfile.ZipFile(self.path))
            items,self.prefix=archive_entries(self.path,self.zip,pr)
            self.aliases=check_index(items,self.zip)
            self.entries=list(items.values())
            self.size=self.stamp[2]
        self.name=self.path.name

    def unchanged(self,pr):
        if self.zip:
            if self.stamp!=sig(self.path):
                raise ValueError(f"The ZIP changed during comparison • {self.path}")
        else:
            for i in self.entries:
                pr.poll()
                i.check()


def compare(candidate,keepers,progress=None,limit=5000):
    """No CRC-only claims. Compare contents, not archive names or dependency semantics."""
    pr=progress or Progress()
    pr.set("Reading comparison","Counting files")
    with ExitStack() as stack:
        check=Location(candidate,stack,pr)
        keep=[Location(value,stack,pr) for value in dict.fromkeys(keepers)]
        if not keep:
            raise ValueError("Choose a ZIP or folder to keep")
        for k in keep:
            if check.path.is_relative_to(k.path) or k.path.is_relative_to(check.path):
                raise ValueError("Compare independent paths. Neither may contain the other.")
        sizes={i.size for i in check.entries}
        by_size=defaultdict(list)
        for idx,loc in enumerate(keep):
            for i in loc.entries:
                if i.size in sizes:
                    by_size[i.size].append((idx,i))
        total=sum(i.size for i in check.entries)
        checked_bytes=sum(i.size for i in check.entries if i.size in by_size)
        sources=[(idx,i) for pairs in by_size.values() for idx,i in pairs]
        pr.set("Hashing files to keep","SHA-256",sum(i.size for _,i in sources)+checked_bytes)
        hashed={}
        def digest(i,loc):
            key=i.identity
            if key not in hashed:
                hashed[key]=i.copy(pr,loc.zip)
            else:
                pr.step(i.size,i.name)
            return hashed[key]
        # Work in each archive's on-disk order, avoiding repeated ZIP opens.
        index=defaultdict(list)
        for idx,loc in enumerate(keep):
            for i in loc.entries:
                if i.size in sizes:
                    index[i.size,digest(i,loc)].append((idx,i))
        matches=[]
        differences=[]
        coverage=[dict(path=str(k.path),count=0,size=0) for k in keep]
        common=shared=physical=uncovered=renamed=0
        unique=set()
        ext=Counter()
        pr.stage="Comparing file contents"
        for i in check.entries:
            pr.poll()
            candidates=index.get((i.size,digest(i,check)),[]) if i.size in by_size else []
            if candidates:
                target=next(((n,x) for n,x in candidates if x.name==i.name),candidates[0])
                idx,k=target
                linked=i.identity==k.identity
                if linked:
                    shared+=i.size
                elif not check.zip and i.identity not in unique and i.links==1:
                    physical+=i.size
                unique.add(i.identity)
                common+=i.size
                coverage[idx]["count"]+=1
                coverage[idx]["size"]+=i.size
                renamed+=i.name!=k.name
                matches.append(dict(name=i.name,size=i.size,to=k.name,keeper=idx,linked=linked))
            else:
                uncovered+=i.size
                ext[Path(i.name).suffix.lower() or "(no extension)"]+=1
                differences.append(dict(name=i.name,size=i.size))
        for location in [check,*keep]:
            location.unchanged(pr)
        differences.sort(key=lambda r:-r["size"])
        matches.sort(key=lambda r:-r["size"])
        return dict(path=str(check.path),archive=bool(check.zip),disk=check.size,files=len(check.entries),
                    expanded=total,matched=len(matches),common=common,shared=shared,otherPaths=renamed,
                    looseDuplicateBytes=physical,different=len(differences),uncovered=uncovered,
                    byType=dict(ext.most_common(24)),coverage=coverage,skipped=dict(check.skipped),
                    aliases=len(check.aliases),differences=differences[:limit],matches=matches[:limit],
                    checkedBytes=pr.done,limit=limit)


def duplicates(folder,progress=None,limit=2000):
    pr=progress or Progress()
    root=local(folder,True)
    pr.set("Reading project","Counting physical files")
    skipped=Counter()
    entries=list(inventory(root,pr,skipped))
    groups=defaultdict(list)
    identities={}
    shared=0
    for i in entries:
        if i.identity in identities:
            shared+=i.size
            continue
        identities[i.identity]=i
        if i.size:
            groups[i.size].append(i)
    pr.set("Checking possible copies","SHA-256",sum(sz*len(items) for sz,items in groups.items() if len(items)>1))
    pairs=[]
    count=possible=0
    for size,items in sorted(groups.items(),reverse=True):
        if len(items)<2:
            continue
        content=defaultdict(list)
        for i in items:
            content[i.copy(pr)].append(i)
        for sha,items in content.items():
            if len(items)<2:
                continue
            # Hard links outside this selection are not additional savings.
            items.sort(key=lambda i:(-i.links,len(i.name),i.name))
            saves=sum(i.size for i in items[1:] if i.links==1)
            possible+=saves
            count+=len(items)-1
            pairs.append(dict(size=size,bytes=saves,sha=sha,paths=[i.name for i in items]))
    for i in entries:
        pr.poll()
        i.check()
    return dict(path=str(root),files=len(entries),shared=shared,skipped=dict(skipped),
                size=sum(i.size for i in identities.values()),duplicateFiles=count,duplicateBytes=possible,
                groups=len(pairs),pairs=pairs[:limit],limit=limit)
