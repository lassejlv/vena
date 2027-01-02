# Checks the Windows package of Vigil as a player would get it: unpacks it into a
# folder with a space and an accent, plays recorded chapters with only Windows'
# own folders in PATH, opens a window, lists every library that the program has
# loaded, ends it the hard way, and sees what is left behind.
# It needs no compiler. Without a Vulkan driver it skips the window.
#
#   release-check.ps1 PACKAGE
param([Parameter(Mandatory=$true)][string]$Package)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
$name = Split-Path $Package -Leaf
$want = (Get-Content "$Package.sha256").Split(' ')[0]
if ((Get-FileHash $Package -Algorithm SHA256).Hash -ne $want) { throw "Wrong checksum for $name" }
$version = [regex]::Match((Get-Content -Raw examples\vigil\package.blood), 'version: *"([^"]*)"').Groups[1].Value
$work = Join-Path ([IO.Path]::GetTempPath()) "vigil-check-$PID"
$place = Join-Path $work 'Spil på disk'
$data = Join-Path $work 'data'
New-Item -ItemType Directory -Force $place, $data | Out-Null
Expand-Archive -LiteralPath $Package $place
$game = Join-Path $place 'Vigil\Vigil.exe'
$system = $env:SystemRoot
$drivers = if ($env:CACHE) { [IO.Path]::GetFullPath($env:CACHE) } else { $place }
$oldPath = $env:PATH
$env:PATH = "$system\System32;$system"
if ($env:VULKAN_LOADER) { $env:PATH = "$env:VULKAN_LOADER;$env:PATH" }
$env:LOCALAPPDATA = $data
function Play { # options
    $said = Join-Path $work 'said.txt'
    $run = Start-Process $game -ArgumentList $args -WorkingDirectory $work -RedirectStandardOutput $said -Wait -PassThru
    if ($run.ExitCode -ne 0) { throw "Vigil $args ended with $($run.ExitCode)" }
    $text = Get-Content -Raw $said
    Write-Host $text
    $text
}
function Left { Get-ChildItem $data -Recurse -File | ForEach-Object { $_.FullName.Substring($data.Length + 1) } }
try {
    $about = Play --version
    if ($about -notmatch [regex]::Escape("Vigil $version (") -or $about -match 'built from source') { throw 'Wrong version or no commit' }
    foreach ($chapter in 'ruin', 'cistern', 'crown') {
        $run = Play --chapter $chapter --demo --record "$work\$chapter.replay".Replace('\', '/')
        if ($run -notmatch 'Phase\.(Won|Playing) / [1-9]\d* checkpoints') { throw "The run of $chapter did not get through" }
    }
    if (Left) { throw "Left behind: $(Left)" }
    if ($env:VULKAN_LOADER) {
        $run = Start-Process $game -ArgumentList '--mute', '--width', '480', '--height', '270' -WorkingDirectory $work -PassThru
        Start-Sleep 25
        if ($run.HasExited) { throw "The window closed with $($run.ExitCode)" }
        $outside = $run.Modules | ForEach-Object FileName | Where-Object {
            !$_.StartsWith($system, 'OrdinalIgnoreCase') -and !$_.StartsWith($place, 'OrdinalIgnoreCase') -and !$_.StartsWith($drivers, 'OrdinalIgnoreCase') }
        Write-Host "Loaded $($run.Modules.Count) libraries. From outside Windows, the package and the software driver: $(@($outside).Count)"
        if ($outside) { throw "Needs a library from outside: $outside" }
        Get-Content "$data\Vena\vigil\running.log" -Raw | Write-Host
        Stop-Process $run -Force
        $run.WaitForExit()
        # The next start finds the log of the one that was ended.
        $run = Start-Process $game -ArgumentList '--mute', '--width', '480', '--height', '270', '--frames', '30' -WorkingDirectory $work -PassThru -Wait
        if ($run.ExitCode -ne 0) { throw "The next start ended with $($run.ExitCode)" }
        $report = Play --status
        foreach ($part in "Version: $version", 'System: Windows', 'Graphics: llvmpipe', 'VigilStage.Title') { if ($report -notmatch [regex]::Escape($part)) { throw "The report does not say $part" } }
        if ($report -match "\b$([regex]::Escape($env:USERNAME))\b" -or $report -match '[A-Za-z]:[\\/]') { throw 'The report has a name or a folder in it' }
        Write-Host "Left: $(Left)"
    }
    Write-Output "$name passed."
} finally {
    $env:PATH = $oldPath
    if ($run -is [Diagnostics.Process] -and !$run.HasExited) { Stop-Process $run -Force }
    Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue
}
