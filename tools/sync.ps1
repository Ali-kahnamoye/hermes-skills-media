<#
.SYNOPSIS
    Refresh this repository from the live Hermes skills directory and rebuild the docs.

.DESCRIPTION
    Only the categories already present in this repo are copied: the archive repo has all of them,
    a per-category repo has just its own.

.EXAMPLE
    pwsh -File .\tools\sync.ps1
    $env:HERMES_SKILLS = 'D:\hermes\skills'; pwsh -File .\tools\sync.ps1
#>
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)

if ($env:HERMES_SKILLS) {
    $src = $env:HERMES_SKILLS
} elseif (Test-Path (Join-Path $env:LOCALAPPDATA 'hermes\skills')) {
    $src = Join-Path $env:LOCALAPPDATA 'hermes\skills'
} else {
    $src = Join-Path $HOME '.hermes\skills'
}
if (-not (Test-Path $src)) { throw "source skills directory not found: $src" }

$dest = Join-Path $here 'skills'
Write-Host "source: $src"
Write-Host "target: $dest"

$cats = @()
if (Test-Path $dest) {
    $cats = Get-ChildItem -Directory $dest | Select-Object -ExpandProperty Name
}

New-Item -ItemType Directory -Force -Path $dest | Out-Null
if ($cats.Count -eq 0) {
    foreach ($item in Get-ChildItem -Force $src) {
        if ($item.Name -eq '.hub') { continue }
        Copy-Item -Recurse -Force $item.FullName (Join-Path $dest $item.Name)
    }
} else {
    foreach ($c in $cats) {
        $from = Join-Path $src $c
        if (-not (Test-Path $from)) { Write-Warning "category '$c' not found in $src"; continue }
        $to = Join-Path $dest $c
        if (Test-Path $to) { Remove-Item -Recurse -Force $to }
        Copy-Item -Recurse -Force $from $to
        Write-Host "  synced $c"
    }
}

Get-ChildItem -Path $dest -Recurse -Directory -Filter '__pycache__' -ErrorAction SilentlyContinue |
    Remove-Item -Recurse -Force
Get-ChildItem -Path $dest -Recurse -File -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -eq 'Thumbs.db' -or $_.Name -eq '.DS_Store' -or $_.Extension -eq '.pyc' } |
    Remove-Item -Force

$py = Get-Command python3 -ErrorAction SilentlyContinue
if (-not $py) { $py = Get-Command python -ErrorAction SilentlyContinue }
if (-not $py) { throw "python not found on PATH (needed to rebuild README.md and index.json)" }
& $py.Source (Join-Path $here 'tools\build_index.py') $here
Write-Host "done. review with 'git status' and commit."
