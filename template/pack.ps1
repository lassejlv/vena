# Builds the game and puts everything a player needs into build\package\mygame.
# Run it in a Developer PowerShell with Blood and Clang in PATH:
#   .\pack.ps1 -SdlRoot C:\SDKs\SDL3-3.4.22
param([Parameter(Mandatory=$true)][string]$SdlRoot)
$ErrorActionPreference = 'Stop'
$game = 'mygame'
function Check($what) { if ($LASTEXITCODE -ne 0) { throw "$what failed with $LASTEXITCODE" } }
$sdk = (Resolve-Path -LiteralPath $SdlRoot).Path
if (!(Test-Path "$sdk\lib\x64\SDL3.lib")) { throw 'Set -SdlRoot to the extracted SDL3 Visual C++ development folder.' }
$oldLib = $env:LIB
Push-Location $PSScriptRoot
try {
    $env:LIB = "$sdk\lib\x64;$env:LIB"
    & blood pkg fetch | Out-Null
    Check 'Fetching Vena'
    $vena = (& blood pkg info vena --json | ConvertFrom-Json).cache_path
    $out = "build\package\$game"
    if (Test-Path $out) { Remove-Item $out -Recurse }
    New-Item -ItemType Directory $out | Out-Null
    & blood build "$game.main" --release --opt 3 -o "$out\$game.exe"
    Check 'The build'
    # Without this a second, black window for text opens beside the game. Comes with Visual Studio.
    & editbin /NOLOGO /SUBSYSTEM:WINDOWS "$out\$game.exe"
    Check 'Hiding the text window'
    Copy-Item assets "$out\assets" -Recurse
    # Blood's library, SDL, the fonts and Vena are part of every game.
    Copy-Item "$sdk\lib\x64\SDL3.dll" $out
    Copy-Item "$sdk\LICENSE.txt" "$out\SDL-LICENSE.txt"
    $blood = Split-Path (Split-Path (Get-Command blood -CommandType Application | Select-Object -First 1).Source)
    Copy-Item "$blood\LICENSE" "$out\BLOOD-LICENSE.txt"
    Copy-Item "$blood\THIRD-PARTY-NOTICES.md" "$out\BLOOD-THIRD-PARTY-NOTICES.md"
    Copy-Item "$blood\UNICODE-LICENSE.txt" $out
    Copy-Item "$vena\fonts\LICENSE.md" "$out\FONT-LICENSES.md"
    if (Test-Path "$vena\LICENSE") { Copy-Item "$vena\LICENSE" "$out\VENA-LICENSE.txt" }
    else { Write-Warning 'Vena has no licence yet. Ask its author before you give this package to anyone.' }
    Write-Output "Built $out"
} finally {
    $env:LIB = $oldLib
    Pop-Location
}
