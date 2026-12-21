# Install the seven editing skills for this user. No elevation required.
$ErrorActionPreference = 'Stop'
$base = if ($env:SKILLS_HOME) { $env:SKILLS_HOME } else { $HOME }
$stamp = [guid]::NewGuid().ToString('N')
$tmp = Join-Path ([IO.Path]::GetTempPath()) "edit-video-$stamp"
$null = New-Item -ItemType Directory -Path $tmp
$names = 'edit-video','edit-rough-cut','edit-color-grade','edit-storyboard','edit-broll','edit-motion-graphics','edit-sound'
try {
    $zip = Join-Path $tmp 'workflow.zip'
    Invoke-WebRequest -UseBasicParsing -Uri 'https://raw.githubusercontent.com/push-on/skills/6105e4dad93481c52ddb2f5a00c89f2bd6d37d3e/docs/downloads/edit-video.zip' -OutFile $zip
    if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne 'e8503bfce3f6cd976bddf6dcbd7ae45a4eec9169fe2040df9931364a7a431cc3') { throw 'Unexpected download. Nothing installed.' }
    Expand-Archive -LiteralPath $zip -DestinationPath $tmp -Force
    foreach ($name in $names) {
        if (!(Test-Path -LiteralPath (Join-Path $tmp "$name/SKILL.md"))) { throw "Missing $name" }
    }
    $apps = @('.claude','.codex','.gemini' | Where-Object { Test-Path -LiteralPath (Join-Path $base $_) -PathType Container })
    if (!$apps.Count) { $apps = @('.claude','.codex') }
    foreach ($app in $apps) {
        $dir = Join-Path $base "$app/skills"
        $backup = Join-Path $base "$app/skill-backups/$stamp"
        $null = New-Item -ItemType Directory -Force -Path $dir
        $saved = @()
        $added = @()
        try {
            foreach ($name in ($names + 'video-edit-pipeline')) {
                $path = Join-Path $dir $name
                if (Test-Path -LiteralPath $path) {
                    $null = New-Item -ItemType Directory -Force -Path $backup
                    [IO.Directory]::Move($path,(Join-Path $backup $name))
                    $saved += $name
                }
                if ($name -eq 'video-edit-pipeline') { continue }
                $added += $name
                Copy-Item -LiteralPath (Join-Path $tmp $name) -Destination $path -Recurse
                if (!(Test-Path -LiteralPath (Join-Path $path 'SKILL.md'))) { throw "Failed to install $name" }
            }
        } catch {
            foreach ($name in $added) {
                $path = Join-Path $dir $name
                if (Test-Path -LiteralPath $path) { [IO.Directory]::Move($path,"$path.incomplete-$stamp") }
            }
            foreach ($name in $saved) { [IO.Directory]::Move((Join-Path $backup $name),(Join-Path $dir $name)) }
            throw
        }
        if ($saved.Count) { Write-Host "Previous versions saved in $backup" }
        Write-Host "Installed 7 skills in $dir"
    }
    Write-Host 'Restart your assistant and ask it to use edit-video.'
} finally {
    if ((Resolve-Path -LiteralPath $tmp).Path -eq [IO.Path]::GetFullPath((Join-Path ([IO.Path]::GetTempPath()) "edit-video-$stamp"))) {
        Remove-Item -LiteralPath $tmp -Recurse -Force
    }
}
