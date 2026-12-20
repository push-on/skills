# Setup (any computer)

Assume the user may be new to this. Use short sentences and one step at a time. **Ask before installing anything or creating any account.** Never print API key values: only check whether a key is set.

## 1. Detect the machine
Fastest: `python scripts/check_setup.py` (Windows: `python -X utf8 ...`; mac/Linux: `python3`). It prints the whole table below with this OS's install commands. If Python itself is missing, check by hand and report a ✅ / ❌ table:

| Check | Windows (PowerShell) | macOS / Linux (bash/zsh) |
|---|---|---|
| OS, CPU, GPU | `Get-CimInstance Win32_VideoController` | `uname -a`, mac: `system_profiler SPDisplaysDataType`, Linux: `nvidia-smi` |
| ffmpeg (required) | `ffmpeg -version` | same |
| Python 3.10+ (required) | `python --version` | `python3 --version` |
| numpy, scipy, Pillow | `python -c "import numpy, scipy, PIL"` | `python3 -c ...` |
| Node 18+ (motion graphics) | `node -v` | same |
| git | `git --version` | same |
| Fonts | Helvetica Neue, Li Ador Noirrit (Bangla), or brand fonts | mac has Helvetica Neue built in |

## 2. Install what's missing (ask first, one command at a time)

| Tool | Windows | macOS | Linux (Debian/Ubuntu) |
|---|---|---|---|
| ffmpeg | `winget install Gyan.FFmpeg` | `brew install ffmpeg` | `sudo apt install ffmpeg` |
| Python | `winget install Python.Python.3.12` | `brew install python@3.12` | `sudo apt install python3 python3-venv python3-pip` |
| Node LTS | `winget install OpenJS.NodeJS.LTS` | `brew install node` | `sudo apt install nodejs npm` (or nvm) |
| git | `winget install Git.Git` | `xcode-select --install` | `sudo apt install git` |
| Python libs | `pip install numpy scipy pillow` (use a venv: `python -m venv .venv`) | same with `python3` | same |

Homebrew on a Mac without it: https://brew.sh (one pasted command). After installing on Windows, close and reopen the terminal so PATH updates. Scoop (`scoop install ffmpeg nodejs-lts python git`) is an alternative to winget.

Python note: on Windows run Python helpers with `python -X utf8 ...`, or Bangla and other non-Latin text crashes the console. On mac/Linux UTF-8 is the default.

## 3. Transcription (word-level timestamps are required)
Reuse the selected tool when available. Prefer an appropriate local option if privacy matters. Confirm external uploads or charges before proceeding.

| Option | In plain words | Best for |
|---|---|---|
| **Deepgram** (Nova-3) | Online. Needs an account and API key; has free credit | Bangla + English mix (writes English words in Bangla script, accurate), fast |
| **ElevenLabs Scribe** | Online, API key | Many languages, keeps filler words |
| **Whisper / whisper.cpp** | Free, offline, slower | English. **Unusable on Bangla** in tests: it looped on one wrong phrase |
| **Parakeet / Canary** (NVIDIA NeMo) | Free, offline, needs a good GPU | English and European languages, very accurate word times |
| **scribe** (the user's own CLI, if present) | Wraps all of the above: `scribe -l bn <files>` for Bangla via Deepgram (Bangla and English passes merged, so English words come out in English letters), `-s srt,caps` for captions, `--accurate` for Parakeet, `-w` word times, `scribe keys` opens a window where the user pastes keys | Whatever is installed. Check `scribe --doctor` |

Keys: the user saves them, never in chat. Either the tool's own key window (`scribe keys`), or a `.env` file in the project (`DEEPGRAM_API_KEY=...`). Then Claude makes one tiny test request.
Save transcripts in `02 Project files/Transcripts` and reuse them; re-transcribe only if the media changed.

## 4. Engines (install when the stage needs them)

**video-use** (transcript-driven cutting helpers; optional, the bundled scripts cover the core):
```
git clone https://github.com/browser-use/video-use
cd video-use && python -m venv .venv && .venv/bin/pip install -e .     # Windows: .venv\Scripts\pip
```
Link or copy it into the skills folder (`~/.claude/skills/video-use`) if the user wants it as a skill. Use its transcript packer (`helpers/pack_transcripts.py`) to read takes side by side. Don't use its ElevenLabs-only transcribe step if the user picked another engine; feed it any transcriber's word JSON.

**HyperFrames** (HTML + GSAP compositions rendered to video by headless Chrome; used for all motion graphics):
```
npx --yes hyperframes@0.9.19 --help        # no install needed, Node 18+
npx --yes hyperframes@0.9.19 render --fps 24000/1001 --quality looks --workers 6 -o out.mp4      # in the composition folder
npx --yes hyperframes@0.9.19 snapshot --at 1.0,5.2 --no-end -o snaps                               # quick frame checks
```
Pin the version, so a later release doesn't change the render. `--quality draft` is fast for checks; `--quality delivery --video-frame-format png` for finals. `--resolution 4k` for 4K masters.
Fallback if HyperFrames is unavailable: the same HTML/GSAP page captured with Playwright frame by frame, or ffmpeg overlays for simple text. Say so before falling back.

**Review app**: Review Room (timecoded comments, pins, drawings, versions, an MCP server for Claude):
```
npm install -g github:push-on/review-room#release
reviewroom serve --open                # http://127.0.0.1:8765
reviewroom setup                       # connects its MCP tools to Claude Code (Codex/Gemini: add its MCP server in their config, or use the CLI/HTTP API)
```
Check the live installation and library settings first. For a source checkout use node bin/reviewroom.js serve --open when needed. Follow review.md if unavailable.

## 5. Assets the workflow expects (ask where they are on this machine)
- **Brand kit**: logo PNG/SVG (white and colour), fonts, brand colours.
- **SFX library**: whooshes (air, punch, light), risers, impacts/booms, shines/sparkles, foley (lock, paper, card), button clicks. Any good library works. Keep a path list in `project.md`.
- **Music library**: tracks with BPM/genre in the file names or tags.
- **Overlays**: light leaks (orange wipe), film textures.
- **Icons**: Lucide (open source, ISC). `npm i lucide` or the CDN `https://unpkg.com/lucide@latest`. Bundle the file into the composition so renders work offline.
- **GSAP**: `npm i gsap`. Copy `gsap.min.js` and `CustomEase.min.js` into the composition's `assets/vendor/`.

## 6. Paths on a different machine
The scripts take every path as an argument; nothing is hard-coded to one PC. If an old project uses fixed drive letters (e.g. `D:\`, `F:\`) and they don't exist here:
- Windows: map them with `subst D: C:\D` (ask before adding a logon task so it survives reboots), or update the few paths in the project's scripts.
- mac/Linux: use a symlink, or update the paths.
Prefer updating paths in project files when there are only a few; say which files you'd change first.

## 7. GPU notes
- NVIDIA: ffmpeg NVENC (`hevc_nvenc -preset p7 -tune hq -rc vbr -cq 12-14`) for fast intermediates. Vulkan libplacebo can apply 3D LUTs on the GPU. HEVC 4:2:2 10-bit (Sony S-Log) has no hardware decode before RTX 50, so decode on CPU.
- Apple Silicon: `hevc_videotoolbox` / `h264_videotoolbox` for fast encodes; keep finals on libx264/libx265 for quality control.
- No GPU: libx264 `-preset medium -crf 14` drafts are fine; run segments in parallel (`--jobs`).
- Show render progress (frame / total, ETA) for anything longer than a minute.

## 8. Done
Confirm in one line, e.g. "ffmpeg ✅ Python ✅ Node ✅ Deepgram ✅ HyperFrames ✅ Review Room ✅". List anything that needs the user (keys, sign-ins).
