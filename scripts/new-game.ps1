# Make a new game.
#   new-game.ps1 -Name orbit                      inside this workspace, from games\starter
#   new-game.ps1 -Name orbit -To C:\games\orbit   in a folder of its own, from template\. It uses
#                                                 the commit of Vena that is checked out here
# VENA_URL names another copy of Vena for a game of its own, such as file:///C:/vena.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[a-z][a-z0-9_]{0,122}$')][string]$Name,
    [string]$To
)
$ErrorActionPreference = 'Stop'
if ($Name -cnotmatch '^[a-z][a-z0-9_]{0,122}$') { throw 'Use lowercase letters, digits and underscores.' }
if ($To) { $To = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($To) }
Push-Location (Join-Path $PSScriptRoot '..')
try {
    if ($To) {
        if ($Name -in 'vena','std') { throw "The name $Name is taken. Choose another." }
        if (Test-Path $To) { throw "$To exists already. Choose a new folder." }
        $url = if ($env:VENA_URL) { $env:VENA_URL } else { 'https://github.com/lassejlv/vena' }
        $rev = git rev-parse HEAD
        New-Item -ItemType Directory -Path "$To\assets\levels\$Name" -Force | Out-Null
        foreach ($file in 'package.blood','main.blood','game.blood','screens.blood','game_tests.blood','README.md','pack.sh','pack.ps1','.gitignore') {
            $text = (Get-Content -Raw "template\$file" -Encoding UTF8).Replace('mygame',$Name).Replace('My game',$Name)
            $text = $text -replace 'url: "[^"]*", branch: "main"',"url: `"$url`", rev: `"$rev`""
            [System.IO.File]::WriteAllText("$To\$file",$text,[System.Text.UTF8Encoding]::new($false))
        }
        Copy-Item 'template\assets\levels\mygame\*' "$To\assets\levels\$Name"
        Push-Location $To
        try {
            & blood pkg lock
            if ($LASTEXITCODE -ne 0) { throw "Blood could not fetch Vena $rev from $url. Is that commit pushed?" }
            & blood test --release
            if ($LASTEXITCODE -ne 0) { throw 'The test of the new game failed' }
        } finally { Pop-Location }
        Write-Output "Made $To. Run it there with: blood run $Name.main --release"
        return
    }
    $game = Join-Path 'games' $Name
    if (Test-Path $game) { throw "Already exists: $game" }
    New-Item -ItemType Directory -Path "$game\src" | Out-Null
    foreach ($file in 'package.blood','src\main.blood','src\game_tests.blood') {
        $source = Get-Content -Raw -LiteralPath "games\starter\$file" -Encoding UTF8
        $code = $source.Replace('game_starter',"game_$Name").Replace('"Starter"',('"' + $Name + '"')).Replace('"starter"',('"' + $Name + '"')).Replace('games/starter/assets/levels/starter',"games/$Name/assets/levels/$Name")
        [System.IO.File]::WriteAllText((Join-Path (Get-Location).Path "$game\$file"),$code,[System.Text.UTF8Encoding]::new($false))
    }
    New-Item -ItemType Directory -Path "$game\assets\levels" | Out-Null
    Copy-Item 'games\starter\assets\levels\starter' "$game\assets\levels\$Name" -Recurse
    & blood test "game_$Name"
    if ($LASTEXITCODE -ne 0) { throw 'Generated game test failed' }
    Write-Output "Edit $game\src\main.blood or $game\assets\levels\$Name\yard.level.json and run blood run game_$Name.main --release"
} finally {
    Pop-Location
}
