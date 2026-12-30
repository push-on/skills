# Push On skills

[Editing prompts](https://push-on.github.io/skills/) · [Skill library](https://push-on.github.io/skills/downloads.html) · [Download all ten skills](https://push-on.github.io/skills/downloads/skills.zip)

- [Edit Video](skills/edit-video) · [Download the complete seven-skill workflow](https://push-on.github.io/skills/downloads/edit-video.zip)
  1. [Rough Cut](skills/edit-rough-cut)
  2. [Color Grade](skills/edit-color-grade)
  3. [Storyboard](skills/edit-storyboard)
  4. [B-roll](skills/edit-broll)
  5. [Motion Graphics](skills/edit-motion-graphics)
  6. [Sound](skills/edit-sound)

- [Siraj Video](skills/siraj-video) · [Download](https://push-on.github.io/skills/downloads/siraj-video.zip)
- [Article Highlights](skills/article-highlights) · [Download](https://push-on.github.io/skills/downloads/article-highlights.zip)
- [HL / OneRail HyperFrames](skills/hl-onerail-hyperframes) · [Download](https://push-on.github.io/skills/downloads/hl-onerail-hyperframes.zip)

## Installation

Open [Editing prompts](https://push-on.github.io/skills/). Find **Setup instructions** and click **Copy**, paste into Claude Code or Codex and press Send.

In Claude Code, the main setup prompt asks Claude to save a short reply preference for all your projects. It uses your personal CLAUDE.md. To undo this, ask Claude to remove only the section between the push-on:plain-replies markers, including the markers. The website itself cannot change your files. All other prompts use the same style for the current chat without saving it. Required permissions still apply.

The [Windows](install.ps1) and [Bash](install.sh) scripts install the seven editing skills, verify the archive checksum and back up earlier versions. They target existing Claude, Codex and Gemini user directories. On a new machine with none of these directories, they create Claude and Codex skill folders. Fonts, applications, media and third-party tools are separate. Restart the assistant after installation.

For a full edit, start with **Edit Video** and install all seven folders side by side. Move the retired `video-edit-pipeline` out of your active skills first. Stage downloads are for updating individual folders. External reference packs and boards are excluded.

Extract the ZIP and copy each desired folder containing SKILL.md to ~/.codex/skills/ or ~/.claude/skills/. Back up any existing copy first. Restart the assistant and ask it to list the installed skill. Read the individual setup instructions before rendering.

For external skills, tools and MCP servers, choose **Copy prompt** and paste it into your coding assistant. Each prompt points to the upstream project or service. Some tools require an account, separate app, subscription or compatible host. The guide itself installs nothing.

## Picture and sound review

The seven editing skills use [one review guide](skills/edit-video/references/astra-review.md) to compare the spoken line, visible action and sound cue at the same moment. With Astra or another compatible assistant, audition authorized music under dialogue and inspect the results after encoding. The optional [local helper](skills/edit-video/scripts/review_window.py) uses Python 3, FFmpeg and ffprobe to extract frames and listening copies. It does not upload media. Sampled checks and complete playback are logged separately.

## Public editions

Only the ten custom skill folders are maintained here. The other tools remain with their authors. This is a public snapshot, with private client notes, media, publisher captures and proprietary fonts excluded. Article Highlights includes source links and shot notes in place of reference images. The HL layout kit uses system type and a generated pattern. Install GSAP separately as described in its tools guide. Supply your own licensed media and confirm usage rights. Project names identify workflow styles and do not imply endorsement.

The site is served from docs. To refresh the ZIP files after editing the public folders, run `python package.py` from the repository root. The installers pin the workflow ZIP by commit and SHA-256. When the workflow changes, update both installers and then pin the new installer commit in the homepage. Review changes before publishing. Keep credentials, client files and external skill folders out of the repository.
