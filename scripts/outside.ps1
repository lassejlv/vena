# The same as outside.sh: a game outside this repository, from template\ in a clean folder
# with a clean package cache, tested, packed and started from somewhere else.
param([Parameter(Mandatory=$true)][string]$SdlRoot)
$ErrorActionPreference = 'Stop'
function Check($what) { if ($LASTEXITCODE -ne 0) { throw "$what failed with $LASTEXITCODE" } }
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$work = Join-Path ([System.IO.Path]::GetTempPath()) "vena-outside-$PID"
New-Item -ItemType Directory $work | Out-Null
$old = $env:VENA_URL, $env:BLOOD_PKG_ALLOW_LOCAL, $env:BLOOD_PKG_CACHE
try {
    $env:VENA_URL = 'file:///' + $root.Replace('\','/')
    $env:BLOOD_PKG_ALLOW_LOCAL = '1'
    $env:BLOOD_PKG_CACHE = "$work\packages"
    & "$root\scripts\new-game.ps1" -Name outside_game -To "$work\outside_game"
    Push-Location "$work\outside_game"
    try {
        blood check
        Check 'blood check'
        & .\pack.ps1 -SdlRoot $SdlRoot
    } finally { Pop-Location }
    $game = "$work\outside_game\build\package\outside_game\outside_game.exe"
    # 2 is a program with windows, 3 one that also opens a text window.
    $bytes = [System.IO.File]::ReadAllBytes($game)
    if ([System.BitConverter]::ToUInt16($bytes,[System.BitConverter]::ToInt32($bytes,60) + 92) -ne 2) { throw 'The game opens a text window' }
    Push-Location $env:SystemRoot
    try {
        & $game --snapshot "$work\picture.png" | Out-Null
        Check 'The picture'
    } finally { Pop-Location }
    # A picture of one color is a few kilobytes.
    if ((Get-Item "$work\picture.png").Length -lt 30000) { throw 'The picture is empty' }
    Write-Output 'A game outside the repository builds, passes its tests and starts from its package.'
} finally {
    $env:VENA_URL, $env:BLOOD_PKG_ALLOW_LOCAL, $env:BLOOD_PKG_CACHE = $old
    Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue
}
