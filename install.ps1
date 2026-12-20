<#
.SYNOPSIS
    Install skills from this archive into a Hermes Agent skills directory.

.EXAMPLE
    pwsh -File .\install.ps1
    pwsh -File .\install.ps1 -Name github,ecc-engineering
    pwsh -File .\install.ps1 -Target D:\hermes\skills
#>
param(
    [string[]]$Name = @(),
    [string]$Target = ""
)

$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$src  = Join-Path $here 'skills'

# `pwsh -File install.ps1 -Name a,b` passes ONE literal string, so split on , and ;
$Name = @($Name | ForEach-Object { $_ -split '[,;]' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })

if (-not (Test-Path $src)) {
    throw "skills/ not found next to this script ($src)"
}

if (-not $Target) {
    if ($env:HERMES_SKILLS) {
        $Target = $env:HERMES_SKILLS
    } elseif ((Test-Path $env:LOCALAPPDATA) -and (Test-Path (Join-Path $env:LOCALAPPDATA 'hermes'))) {
        $Target = Join-Path $env:LOCALAPPDATA 'hermes\skills'
    } else {
        $Target = Join-Path $HOME '.hermes\skills'
    }
}
New-Item -ItemType Directory -Force -Path $Target | Out-Null

$all = Get-ChildItem -Path $src -Recurse -Filter 'SKILL.md' -File
$installed = 0
$found = @()

foreach ($md in $all) {
    $dir  = $md.Directory
    $rel  = $dir.FullName.Substring($src.Length).TrimStart([char[]]@('\', '/'))
    $skillName = $dir.Name
    $found += $skillName
    if ($Name.Count -gt 0 -and ($Name -notcontains $skillName) -and ($Name -notcontains $rel)) {
        continue
    }
    $destDir = Join-Path $Target $rel
    if (Test-Path $destDir) { Remove-Item -Recurse -Force $destDir }
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $destDir) | Out-Null
    Copy-Item -Recurse -Force $dir.FullName $destDir
    Write-Host ("  + {0}" -f $rel)
    $installed++
}

Write-Host ""
Write-Host ("installed {0} skill(s) into {1}" -f $installed, $Target)
if ($Name.Count -gt 0) {
    $missing = $Name | Where-Object { $found -notcontains $_ }
    if ($missing) { Write-Warning ("no skill found for: {0}" -f ($missing -join ', ')) }
}
Write-Host "restart Hermes (or start a new session) to pick them up."
