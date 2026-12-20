"""Portable integrity check & path restoration. Only the standard library is needed."""
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import sys
from pathlib import Path

META = "_EditPack"
BUFFER = 2**20
DEVICES = re.compile(r"(?i)^(?:CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[0-9¹²³])(?:[ .]|$)")


def clean(name):
    if (not isinstance(name, str) or len(name) > 4096 or
            any(part in ("", ".", "..") or part[-1] in " ." or DEVICES.match(part)
                or re.search(r'[\x00-\x1f\\:?*"|<>]', part) for part in name.split("/"))):
        raise ValueError(f"Unsafe relative path {str(name)[:150]!r}")
    return name


def linklike(st):
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & 1024)


def guarded(root, name):
    path = root
    for part in clean(name).split("/"):
        path /= part
        if os.path.lexists(path) and linklike(path.lstat()):
            raise ValueError(f"Link in restore path {name}")
    return path


def manifest_map(data):
    if data.get("format") != "EditPack/1":
        raise ValueError("Unknown manifest format")
    seen, files = set(), {}
    for rec in data["files"]:
        name = clean(rec["path"])
        if name.casefold() in seen or not re.fullmatch("[0-9a-f]{64}", rec["sha256"]) or rec["size"] < 0:
            raise ValueError(f"Invalid manifest entry {name}")
        files[name] = rec
        seen.add(name.casefold())
    aliases = data.get("aliases", {})
    for name, target in aliases.items():
        if clean(name).casefold() in seen or target not in files or name.split("/")[0].casefold() == META.casefold():
            raise ValueError(f"Invalid duplicate path {name}")
        seen.add(name.casefold())
    return files, aliases


def digest(path):
    acc = hashlib.sha256()
    with path.open("rb") as f:
        while buf := f.read(BUFFER):
            acc.update(buf)
    return acc.hexdigest()


def restore(root, check_only=False, report=print):
    root = Path(root).resolve(strict=True)
    data = json.loads(guarded(root, META + "/manifest.json").read_bytes())
    files, aliases = manifest_map(data)
    missing = []
    for i, name in enumerate([*files, *aliases]):
        if i % 500 == 0:
            report(f"Checking {i + 1:,} of {len(files)+len(aliases):,} paths")
        path = guarded(root, name)
        if name in aliases and not path.exists():
            missing.append(name)
            continue
        rec = files[aliases.get(name, name)]
        if not path.is_file() or path.stat().st_size != rec["size"] or digest(path) != rec["sha256"]:
            raise ValueError(f"Changed or missing file. Nothing will be overwritten.\n{name}")
    if check_only and missing:
        raise ValueError(f"{len(missing)} duplicate paths still need restoration")
    need = sum(files[aliases[name]]["size"] for name in missing)
    if need > shutil.disk_usage(root).free:
        raise OSError(f"Need {need/1e9:.2f} GB free to restore duplicate paths")
    for name in missing:
        path, src = guarded(root, name), guarded(root, aliases[name])
        path.parent.mkdir(parents=True, exist_ok=True)
        with src.open("rb") as inp, path.open("xb") as out:
            try:
                shutil.copyfileobj(inp, out, BUFFER)
                out.close()
                if digest(path) != files[aliases[name]]["sha256"]:
                    raise ValueError(f"Copy check failed for {name}")
            except BaseException:
                out.close()
                path.unlink(missing_ok=True)
                raise
    report(f"Verified {len(files):,} files. Restored {len(missing):,} duplicate paths.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-only", action="store_true")
    try:
        restore(Path(__file__).resolve().parents[1], ap.parse_args().check_only)
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(str(exc))
