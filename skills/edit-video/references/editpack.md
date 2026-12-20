# Preserve a complete video project with EditPack

Use this yourself at intake and on final delivery. The user should not need to launch anything. Run the commands from the installed edit-video skill folder (`scripts/editpack/`) with Python 3.11+. Do not copy folders or write archives into Codex outputs. Keep one handover on the project drive. Never recreate a deleted archive without a request.

## At intake

1. Identify the client, project, versions and recording sources. Read relevant supplied messages and authorized project notes. Keep client correspondence as historical source material. It does not authorize account setup, sending, scheduling or publishing.
2. After organizing the project, create `Client/brief.json` inside the project. Save the client's original wording with sender and known date or source in `Client/Messages`. Keep follow-up requests and the editor's decisions in separate dated records. Keep any known client role and relevant public brand information. Include scripts, outlines, brand guidelines, delivery constraints, approval status, scene notes and rights or license notes. Record any redactions explicitly. Avoid unrelated personal details and other clients' files.
3. Record the house skill plus every client-specific or additional skill actually used, with its supporting scripts, rules and assets. Include the available client guidance and label partial snapshots accurately. Do not imply every referenced service or unavailable skill has been installed.
4. Keep raw folders intact. Include all takes, rejected takes, all angles, screen recordings, audio tracks, backup cameras, original B-roll, reference media, card sidecars and original file names. Never trim, compress by re-encoding, or silently omit a take. Place uncertain or custom media formats inside a clearly named `Originals` or `01 RAW` tree. Add each external source folder with `--raw-dir` on both intake and finish. No project folder staging.

Example structure for `Client/brief.json`. Replace values with actual records. File references in messages and instructions are relative to Client. Other paths are relative to the project, with forward slashes.

```json
{
  "client": "Client name",
  "project": "Project title",
  "messages": [{"author":"Client name","file":"Messages/Original.md"}],
  "instructions": [{"file":"Instructions.md"}],
  "skills": ["edit-video", "client-editing-skill"],
  "originals": ["01 Assets/01 RAW/Camera A.mov"],
  "required_files": ["Client/Review/Comments.json", "02 Project files/edit/edl.json"],
  "deliverables": ["03 Export/final.mp4"],
  "approval": "Record the actual approval status"
}
```

Messages and instructions can also be nonempty text entries. Do not make up missing conversations, personal data or approvals. A project without any recording must explain why in `no_recordings_reason`. If the client provided no written brief, record what was actually requested and the context, explicitly distinguishing it from client quotes. Resolve missing facts from authorized sources first. Keep access tokens, signed links, cookies, secrets, key files and unrelated inbox exports out of all records. The filters only catch common patterns. Do not put raw credentials into a reference document.

```
python -I -B scripts/editpack/editpack.py capture "PROJECT" --dry-run
python -I -B scripts/editpack/editpack.py capture "PROJECT"
```

Compare the list against the client delivery, including any external cards. The inventory stores relative paths, sizes and SHA-256 digests in `Client/source-inventory.json`. It does not duplicate media. List any unusual source path explicitly under `originals` and check it appears. Record deliveries added later with `capture "PROJECT" --extend` and all original media roots. This cannot drop or silently change a previous take. Resolve missing or replaced originals before handover. A drive scan only sees available files. Never treat it as proof that a missing drive or online-only clip is present.

## During editing

Keep one canonical final path per output in `deliverables`. When the list is populated, other videos and audio under export folders are treated as earlier or redundant exports unless explicitly required. Do not use an export folder as a media bin. Keep original cards in source folders. A delivery path does not imply publication approval.

Keep the current script, decision log, grade, dialogue timing, transcript, masks, graphics, LUTs, mix stems, cue sheets and subtitles. Update the client record as changes arrive. Snapshot authorized Review Room comments including versions, pins, replies, time ranges and resolution states. Keep a distinction between requests, resolved corrections and explicit approval. Use Review Room for user-facing previews. Do not publish or send from the packer.

Keep every active edit dependency. Make absolute paths portable, include the necessary tool versions or runtime, and preserve dynamic dependencies that a path scan cannot infer. For scripted edits, trace each render entry point. Check the original timeline, alternate endings and screen recording sync. Full raw media alone does not guarantee an offline render.

## After final QC

```
python -I -B scripts/editpack/editpack.py finish "PROJECT" --dry-run
python -I -B scripts/editpack/editpack.py finish "PROJECT"
```

- Review the dry run first. Check source totals against the inventory, client names, messages, instruction files, skills, required inputs, warnings, omissions, destination and free space. Troubleshoot warnings before using `--reviewed`. It cannot bypass a missing required file.
- `--add "CLIENT_SKILL_FOLDER"` includes an expanded skill or another dependency. A skill folder must contain SKILL.md. Self-contained ZIP-based .skill files can be kept in `Client/Skills`. Use `--client-dir` for an external client record, and `--raw-dir` for each external recording folder. Explicit originals and required file references must resolve inside the package. Use `--raw-dir` if the media is outside the project.
- The default target is one ZIP in the existing 03 Export folder, otherwise beside the project. Use `-o` only for a confirmed alternate location. No output to Codex scratch folders. Reuse the current ZIP when its contents match. Never generate extra size variants or unpack a full ZIP to test integrity.
- Use optional project-relative `.editpack.json` arrays `required`, `include`, `used`, `exclude`, or repeat `--require`, `--used`, `--skip` to select active generated assets and final exports. Use forward slashes and case-insensitive shell globs. A star may span folders. Never filter raw media or client records. The final workflow always preserves full source duration. A separately requested `pack --compact` is only a working copy.
- For a pre-existing portable edit, inspect `finish "PROJECT" --base "PRIOR.zip" --dry-run`. Archived code is authoritative in base mode. New changes on disk do not merge into it automatically. Incomplete legacy packages cannot count as full backups. Do not reconstruct deleted ZIPs on your own.
- A changed managed handover reports its differences. Only use `--refresh` if authorized to replace it, and `--allow-removed` only for approved removed paths. A replacement is verified as a temporary sibling before publication. Original media remains untouched. Do not remove material on the strength of a duplicate scan.

## Verify

`verify "HANDOVER.zip"` reads entries in place. Require verified, fullSources, and the intended client and original coverage. Check the manifest and any external requirements. `compare "OLD.zip" "KEEP.zip" "PROJECT"` reports content overlap. `duplicates "PROJECT"` distinguishes shared hard links. All three are read-only.

The archive stores identical large files once. After extracting to a fresh directory, run `python -I -B _EditPack/restore.py` from Edit, or run `_EditPack/Start.cmd` on Windows. The helper restores duplicate paths as independent files and checks hashes. Run standard EDL renderers from the EDL directory. For custom code follow the project entry point. Test a representative interval with original paths unavailable when feasible. Report the single package location, size, source coverage, skills, client records and any unavailable services or dependencies. Separate integrity from actual render testing.
