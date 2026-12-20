# Storage

Goal: finish the video using as little disk as possible, without spending editing time or credits on housekeeping, and without ever losing a file the edit still needs. These rules are part of every stage, not a separate cleanup job.

## Where files go
```
02 Project files/edit/
  cache/                 ← everything that can be rebuilt. Nothing else is ever deleted by these rules.
    frames/<composition>-vN/   PNG layers captured from HyperFrames or browser pages, one folder per version
    drafts/                    rebuildable drafts only. Keep linked review sources outside cache.
    masters/                   picture-only renders, before the sound is added
    checks/                    frame grabs, contact sheets, QC stills
    browser/  tmp/             headless browser profiles and scratch files
  masks/                 ← kept: tracked mattes are slow to rebuild. Save 8-bit masks as grayscale PNG (lossless), not raw .npy.
  hf/ mix/ grade/ ...    ← kept: compositions, scripts, EDLs, transcripts, LUTs, mix stems, project.md, review log
03 Export/               ← finished videos only, one copy of each
```
- EditPack already treats folders named `cache` as working files and leaves them out of the handover.
- **One copy of every final.** Never copy finals into extra delivery folders (`Final`, `YouTube`, the project's top level). Upload from `03 Export`. If the user wants a separate delivery folder, put the finals there *instead of* `03 Export`, not in both.
- Never keep a file in two places "to be safe". Review Room is the history of every draft. The version backups (`*_vN_backup`, `revisions/`) hold the small source files.

## While rendering
- Each new version gets a new frame folder (`cache/frames/intro-v4`). Never re-render into the folder a previous version used: the capture step skips frames that already exist, so old frames would slip into the new version unnoticed.
- Keep frame capture as it is (PNG, fast capture). Speed matters more than size here because the cache rules handle size.
- Write a final under a temporary name, check it (`ffprobe` frames, duration, audio), then rename it. Never encode to one folder and copy the result to another.
- Add the sound with `-c:v copy`. Once the muxed file is checked, delete the picture-only file from `cache/masters`: the export holds the identical picture (`ffmpeg -i export.mp4 -map 0:v -c copy picture.mp4` restores it in seconds if only the sound changes).
- Each mix version keeps its own stems, even when a music file is identical: the mix scripts read them per folder.
- After encoding each version, add one entry to `edit/cache-records.json`: `{video, version, time, output, inputs}`, where `inputs` lists the cache folders and files that render read. This is what makes safe cleanup possible later. A render that reads frames from several folders lists all of them.

## Before a 4K or full-length render
Check free space first. The render needs roughly the output size, plus the frames it captures (about 0.65 MB per 1080p PNG frame), plus 15 GB spare. If that isn't free, tell the user how much the cache could free and ask. Never delete anything outside `cache/` to make room.

## At delivery
- Confirm each final exists once in `03 Export`.
- Tell the user the cache size and ask once whether to delete it. Everything outside `cache/` stays.
- A full handover consumes additional space. Check for an existing verified package first. Use the project drive unless directed otherwise. Never stage a duplicate project.

## Duplicates
- Delete a duplicate only when the edit doesn't read that copy, and only after comparing its SHA-256 with the copy that stays. Delete permanently only when the user asked for it.
- These are not duplicates to remove, even when the bytes match: identical frames inside a frame sequence (every frame number is read), the same music in each mix folder, an asset in `01 Assets` and the copy the edit reads from `screen/` or `hf/assets/`, composition files repeated across `hf/` folders, and version backups.
- Never replace duplicates with hard links. Re-rendering one linked frame would overwrite every copy.

## Time and credits
- Never hash or list the whole project while editing. Use folder size totals, and hash only the files about to be deleted.
- Storage work happens at three moments only: before a big render, after a version goes to Review Room (with the tool below), and at delivery. Each check prints a few lines.
- Until the tool below exists, don't clean up during a project unless the space check fails. Do the one cleanup at delivery, with the user's yes.

## Tool to build later: `scripts/cache_guard.py` (requirements, not built yet)
- Python 3.10+, standard library plus ffmpeg, any OS. Every command takes `--edit-dir "<project>/02 Project files/edit"` and prints at most about 10 lines.
- `report`: sizes of `01 Assets`, `02 Project files` (with the cache by subfolder), `03 Export` and loose files, free space, what `clean` would free now, and possible extra copies found by name and size for files of 50 MB or more (report only, never deletes). No hashing. Under 10 seconds for 40,000 files.
- `space --need-gb N`: exits 1 when free space minus N is below the reserve (default: 15 GB or 5% of the drive, whichever is larger).
- `record --video --version --output --inputs ...`: appends one entry to `cache-records.json`, written atomically under a lock file. Warns about inputs that don't exist. Also importable, so render scripts can call it.
- `clean`: a dry run unless `--apply`.
  - Keeps every path used by the latest 2 versions of each video, ordered by the records.
  - Deletes cache entries used only by older versions, plus idle `checks/`, `browser/` and `tmp/` entries.
  - Never touches an entry changed in the last 30 minutes, an entry that contains a link or junction, or any path that resolves outside `cache/`.
  - Stops if the records file is invalid. With no records, deletes only `checks/`, `browser/` and `tmp/`.
  - `--unrecorded` (entries no record mentions) and `--all` (the whole idle cache) run only after the user says yes.
- `drop-master --master --export`: deletes a picture-only file only if it is inside the cache, the export is newer, and both video streams have the same MD5 (`ffmpeg -map 0:v:0 -c copy -f md5 -`).
- Tests on a throwaway project: keeping the latest 2 versions, protection of in-use entries, links, an invalid records file, refusal outside the cache, and an MD5 mismatch.
- Out of scope: duplicate deletion by hash scans, hard links, compressing frames, changing Review Room settings.
- Once it exists: run `clean --apply` after each version is registered in Review Room, `space` before big renders, and `report` at delivery.
