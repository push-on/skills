#!/usr/bin/env bash
set -euo pipefail
base="${SKILLS_HOME:-$HOME}"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
names=(edit-video edit-rough-cut edit-color-grade edit-storyboard edit-broll edit-motion-graphics edit-sound)
curl -fsSL https://raw.githubusercontent.com/push-on/skills/6105e4dad93481c52ddb2f5a00c89f2bd6d37d3e/docs/downloads/edit-video.zip -o "$tmp/workflow.zip"
if command -v sha256sum >/dev/null; then hash=$(sha256sum "$tmp/workflow.zip"); else hash=$(shasum -a 256 "$tmp/workflow.zip"); fi
[[ "${hash%% *}" == e8503bfce3f6cd976bddf6dcbd7ae45a4eec9169fe2040df9931364a7a431cc3 ]] || { echo 'Unexpected download. Nothing installed.' >&2; exit 1; }
if command -v unzip >/dev/null; then unzip -q "$tmp/workflow.zip" -d "$tmp"
elif command -v python3 >/dev/null; then python3 -m zipfile -e "$tmp/workflow.zip" "$tmp"
else echo 'Install unzip or Python 3 first.' >&2; exit 1; fi
for name in "${names[@]}"; do test -f "$tmp/$name/SKILL.md"; done
apps=()
for app in .claude .codex .gemini; do if [[ -d "$base/$app" ]]; then apps+=("$app"); fi; done
if (( ${#apps[@]} == 0 )); then apps=(.claude .codex); fi
for app in "${apps[@]}"; do
    dir="$base/$app/skills"
    mkdir -p "$dir" "$base/$app/skill-backups"
    backup=$(mktemp -d "$base/$app/skill-backups/edit-video.XXXXXXXX")
    rollback() {
        trap - ERR
        for key in "${names[@]}" video-edit-pipeline; do
            if [[ -e "$backup/.added-$key" && -d "$dir/$key" ]]; then mv "$dir/$key" "$backup/.incomplete-$key"; fi
            if [[ -e "$backup/$key" || -L "$backup/$key" ]]; then mv "$backup/$key" "$dir/$key"; fi
        done
        exit 1
    }
    trap rollback ERR
    for name in "${names[@]}" video-edit-pipeline; do
        if [[ -e "$dir/$name" || -L "$dir/$name" ]]; then mv "$dir/$name" "$backup/$name"; fi
        if [[ "$name" == video-edit-pipeline ]]; then continue; fi
        touch "$backup/.added-$name"
        cp -R "$tmp/$name" "$dir/$name"
        test -f "$dir/$name/SKILL.md"
    done
    trap - ERR
    rm -f "$backup"/.added-*
    if ! rmdir "$backup" 2>/dev/null; then echo "Previous versions saved in $backup"; fi
    echo "Installed 7 skills in $dir"
done
echo 'Restart your assistant and ask it to use edit-video.'
