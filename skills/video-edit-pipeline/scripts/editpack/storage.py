"""Read-only project and ZIP inventories. Never extract an input archive."""
from __future__ import annotations
import hashlib
import json
import os
import stat
import threading
import time
import zipfile
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from restore import clean, linklike, META, manifest_map

MB = 1024**2
CHUNK = 2*MB
MAX_ENTRIES = 500_000
class Cancelled(Exception):
    pass


class Progress:
    def __init__(self, emit=None):
        self.emit = emit
        self.event = threading.Event()
        self.last = 0
        self.stage = None
        self.done = self.total = 0

    def poll(self):
        if self.event.is_set():
            raise Cancelled("Cancelled. No package was published.")

    def set(self, stage, title="", total=0):
        self.done, self.total = 0, total
        self.stage = stage
        self.last = 0
        self.step(0, title)

    def step(self, n=0, title=""):
        self.poll()
        self.done += n
        now = time.monotonic()
        if self.emit and (now - self.last > .12 or self.total and self.done == self.total):
            self.last = now
            self.emit(dict(stage=self.stage, title=title, done=self.done, total=self.total))


def local(path, directory=False):
    if not path or not str(path).strip():
        raise ValueError("Choose a local folder" if directory else "Choose a local file")
    s = str(path).strip().strip('"')
    if s.startswith(("\\\\", "//")):
        raise ValueError("Use a local drive, not a network or device path")
    p = Path(s).expanduser().absolute()
    if os.name == "nt" and ":" in str(p)[2:]:
        raise ValueError("Unexpected drive or alternate data stream")
    if p == Path(p.anchor) or (p.is_dir() if directory else p.is_file()) is False:
        raise ValueError(f"Choose an existing {'project folder' if directory else 'file'} • {p}")
    if linklike(p.lstat()):
        raise ValueError(f"Choose the actual folder or file instead of a link • {p}")
    return p.resolve(strict=True)


def stamp(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns


def sig(path):
    s = path.lstat()
    if not stat.S_ISREG(s.st_mode) or linklike(s):
        raise ValueError(f"Not an ordinary file • {path}")
    return stamp(s)


@dataclass(slots=True)
class Item:
    name: str
    path: Path
    size: int
    mark: tuple
    group: str = ""
    member: str = ""
    crc: int | None = None
    packed: int | None = None
    links: int = 1
    expected: str = ""

    @classmethod
    def disk(cls, path, name, s=None):
        s = s or path.lstat()
        if not stat.S_ISREG(s.st_mode) or linklike(s):
            raise ValueError(f"Not an ordinary file • {path}")
        return cls(clean(name), path, s.st_size, stamp(s), links=s.st_nlink)

    @property
    def identity(self):
        return (self.mark[:2] if self.mark[1] else self.path, self.member)

    def check(self):
        if sig(self.path) != self.mark:
            raise ValueError(f"The input changed. Scan again • {self.name}")

    @contextmanager
    def stream(self, z=None):
        if self.member:
            if z:
                with z.open(self.member) as inp:
                    yield inp
            else:
                self.check()
                with zipfile.ZipFile(self.path) as archive, archive.open(self.member) as inp:
                    yield inp
                self.check()
        else:
            self.check()
            with self.path.open("rb") as inp:
                if stamp(os.fstat(inp.fileno())) != self.mark:
                    raise ValueError(f"Source changed • {self.name}")
                yield inp
            self.check()

    def small(self, z=None, limit=16*MB):
        if self.size > limit:
            raise ValueError(f"Metadata too large • {self.name}")
        with self.stream(z) as inp:
            data = inp.read(limit + 1)
        if len(data) != self.size:
            raise ValueError(f"Size mismatch • {self.name}")
        return data

    def copy(self, pr, z=None, dst=None):
        h, size = hashlib.sha256(), 0
        title = PurePosixPath(self.name).name
        with self.stream(z) as inp:
            while chunk := inp.read(CHUNK):
                if dst:
                    dst.write(chunk)
                size += len(chunk)
                h.update(chunk)
                pr.step(len(chunk), title)
        digest = h.hexdigest()
        if size != self.size or self.expected and self.expected != digest:
            raise ValueError(f"Content does not match the recorded source • {self.name}")
        return digest


def hidden_reason(name):
    name = name.lower()
    if name in {".git", ".hg", ".svn", ".venv", "venv", ".pytest_cache", "__pycache__", ".mypy_cache",
                ".ruff_cache", ".trash", "$recycle.bin", ".cache", ".next", ".idea", ".vscode",
                "system volume information", ".ssh", ".aws", ".gnupg", ".azure", ".config"}:
        return "System and cache folders"
    if (name.startswith((".env", "id_rsa", "id_ed25519", "client_secret", "oauth-token",
                          "service-account", "service_account"))
            or name.startswith(("token.", "tokens.", "cookies.", "credentials.", "secrets.")) and not name.endswith((".py",".pyi",".js",".ts"))
            or name in {"media.local.json", ".npmrc", ".netrc", ".pypirc", "auth.json", ".git-credentials"}
            or name.endswith((".pem", ".key", ".pfx", ".p12", ".kdbx"))):
        return "Local settings and credentials"
    if name in {".ds_store", "desktop.ini", "thumbs.db"} or name.endswith((".tmp", ".part", ".partial", ".crdownload")):
        return "Temporary files"
    return ""


def inventory(root, pr, skipped, filter_local=True):
    stack = [(root, "")]
    n = 0
    while stack:
        folder, rel = stack.pop()
        pr.step(0, rel or root.name)
        with os.scandir(folder) as it:
            for e in it:
                n += 1
                if n > MAX_ENTRIES:
                    raise ValueError("More than 500,000 items. Choose a smaller project folder.")
                if n % 256 == 0:
                    pr.step(0, f"{n:,} entries • {rel}")
                name = rel + e.name
                reason = hidden_reason(e.name) if filter_local else ""
                if reason:
                    skipped[reason] += 1
                    continue
                s = e.stat(follow_symlinks=False)
                if linklike(s) or getattr(s, "st_file_attributes", 0) & 4096:
                    skipped["Links or offline files"] += 1
                elif stat.S_ISDIR(s.st_mode):
                    stack.append((Path(e.path), name + "/"))
                elif stat.S_ISREG(s.st_mode):
                    if os.name == "nt" and not s.st_ino:
                        s = Path(e.path).lstat()
                    yield Item.disk(Path(e.path), name, s)
                else:
                    skipped["Special files"] += 1


def archive_entries(path, z, pr=None, strip=True):
    mark = sig(path)
    infos = z.infolist()
    if not infos or len(infos) > MAX_ENTRIES:
        raise ValueError("Empty ZIP or more than 500,000 entries")
    top = set()
    seen = set()
    total = 0
    for i in infos:
        name = clean(i.filename.rstrip("/"))
        if name.casefold() in seen or i.flag_bits & 1 or stat.S_ISLNK(i.external_attr >> 16):
            raise ValueError(f"Duplicate, encrypted or linked ZIP member • {name}")
        seen.add(name.casefold())
        if not i.is_dir():
            top.add(name.split("/", 1)[0] if "/" in name else "")
            total += i.file_size
    if not top or total > max(128*MB, mark[2]*5000):
        raise ValueError("Empty or unusually expanded ZIP. Inspect it separately.")
    prefix = next(iter(top)) + "/" if strip and len(top) == 1 and "" not in top else ""
    items = {}
    for i in infos:
        if not i.is_dir():
            name = i.filename[len(prefix):]
            items[name] = Item(name, path, i.file_size, mark, member=i.filename, crc=i.CRC, packed=i.compress_size)
    for name in items:
        parts = name.split("/")
        if any("/".join(parts[:j]) in items for j in range(1,len(parts))):
            raise ValueError(f"ZIP file and directory have the same path • {name}")
    if pr:
        pr.poll()
    return items, prefix


def read_json(item, z=None):
    try:
        return json.loads(item.small(z).decode("utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError) as e:
        raise ValueError(f"Invalid JSON • {item.name} • {e}") from e


def check_index(items, z):
    """Load integrity constraints but never run any project code."""
    mf = META + "/manifest.json"
    aliases = {}
    if mf in items:
        report=json.loads(items[mf].small(z,limit=128*MB))
        recs, aliases = manifest_map(report)
        if set(recs) != set(items) - {mf}:
            raise ValueError("ZIP contents differ from the EditPack manifest")
        for name, record in recs.items():
            if items[name].size != record["size"]:
                raise ValueError(f"Wrong size • {name}")
            items[name].expected = record["sha256"]
        from handover import validate_archive
        validate_archive(items,aliases,z,report)
    if "cache-index.json" in items and "cache.py" in items and "originals.json" in items:
        catalog = read_json(items["cache-index.json"], z)
        for key, (digest, paths) in catalog.items():
            member = "Packed/" + clean(key)
            if member not in items or not paths:
                raise ValueError(f"Missing layer pack • {member}")
            for path in paths:
                clean(path)
            if items[member].expected and items[member].expected != digest:
                raise ValueError(f"Layer hash mismatch • {member}")
            items[member].expected = digest
        for key, (size, digest) in read_json(items["originals.json"],z).items():
            if clean(key) in items:
                item = items[key]
                if item.size != size or item.expected and item.expected != digest:
                    raise ValueError(f"Source mismatch • {key}")
                item.expected = digest
    return aliases


def verify(path, pr=None, reference=None):
    path = local(path)
    pr = pr or Progress()
    original = sig(path)
    with zipfile.ZipFile(path) as z:
        items, root = archive_entries(path, z, pr)
        aliases = check_index(items, z)
        strong = sum(bool(i.expected) for i in items.values())
        total = sum(i.size for i in items.values())
        pr.set("Verifying ZIP", path.name, total)
        if reference is not None and set(reference) != set(items):
            raise ValueError("Verification failed. ZIP path list changed.")
        for name, item in items.items():
            digest = item.copy(pr,z)
            if reference is not None and reference[name] != digest:
                raise ValueError(f"Source and ZIP bytes differ • {name}")
        if original != sig(path):
            raise ValueError("The ZIP changed during verification")
        mf=META+"/manifest.json"
        coverage=json.loads(items[mf].small(z,limit=128*MB)).get("coverage",{}) if mf in items else {}
        return dict(path=str(path),files=len(items),size=original[2],expanded=total,coverage=coverage,
                    fullSources=coverage.get("policy")=="full-sources-v1",
                    aliases=len(aliases), sha=strong, packs=sum(k.endswith(".pack") for k in items),
                    manifest=META+"/manifest.json" in items, root=root, verified=True)
