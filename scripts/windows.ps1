# From a Developer PowerShell for Visual Studio with Clang and Blood in PATH.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$SdlRoot,
    [ValidatePattern('^[a-z][a-z0-9_]{0,122}$')][string]$Game
)
$ErrorActionPreference = 'Stop'
$sdk = (Resolve-Path -LiteralPath $SdlRoot).Path
$sdl = Join-Path $sdk 'lib\x64'
if (!(Test-Path "$sdl\SDL3.lib") -or !(Test-Path "$sdl\SDL3.dll")) {
    throw 'Set -SdlRoot to the extracted SDL3 Visual C++ development directory.'
}
$oldLib = $env:LIB
$oldPath = $env:PATH
Push-Location (Join-Path $PSScriptRoot '..')
try {
    $env:LIB = "$sdl;$oldLib"
    $env:PATH = "$sdl;$oldPath"
    $out = 'build\windows-x64'
    if ($Game) {
        if (!(Test-Path "games\$Game\package.blood")) { throw "No game named $Game" }
        $out = Join-Path $out "game_$Game"
        $targets = @{}
        $targets[$Game] = "game_$Game.main"
    } else {
        $targets = [ordered]@{ Lab='lab.main'; Vena='gallery.main'; Relay='relay.main'; Starter='game_starter.main' }
    }
    New-Item -ItemType Directory -Force -Path "$out\assets" | Out-Null
    Copy-Item -LiteralPath "$sdl\SDL3.dll" -Destination $out
    Copy-Item -LiteralPath "$sdk\LICENSE.txt" -Destination "$out\SDL-LICENSE.txt"
    if (!$Game) {
        Copy-Item 'assets\beacon.glb' "$out\assets"
        foreach ($source in 'examples\relay\assets','games\starter\assets') {
            Copy-Item "$source\*" "$out\assets" -Recurse -Force
        }
    }
    elseif (Test-Path "games\$Game\assets") { Copy-Item "games\$Game\assets\*" "$out\assets" -Recurse -Force }
    foreach ($target in $targets.GetEnumerator()) {
        & blood build $target.Value --release --opt 3 -o "$out\$($target.Key).exe"
        if ($LASTEXITCODE -ne 0) { throw "Build failed for $($target.Value)" }
    }
    if (!$Game) {
        & "$out\Lab.exe" --verify
        if ($LASTEXITCODE -ne 0) { throw 'Physics replay failed' }
    }
    Write-Output "Built $out"
} finally {
    $env:LIB = $oldLib
    $env:PATH = $oldPath
    Pop-Location
}
