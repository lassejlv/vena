[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[a-z][a-z0-9_]{0,122}$')][string]$Name)
$ErrorActionPreference = 'Stop'
if ($Name -cnotmatch '^[a-z][a-z0-9_]{0,122}$') { throw 'Use lowercase letters, digits and underscores.' }
Push-Location (Join-Path $PSScriptRoot '..')
try {
    $game = Join-Path 'games' $Name
    if (Test-Path $game) { throw "Already exists: $game" }
    New-Item -ItemType Directory -Path "$game\src" | Out-Null
    foreach ($file in 'package.blood','src\main.blood','src\game_tests.blood') {
        $source = Get-Content -Raw -LiteralPath "games\starter\$file" -Encoding UTF8
        $code = $source.Replace('game_starter',"game_$Name").Replace('"Starter"',('"' + $Name + '"'))
        [System.IO.File]::WriteAllText((Join-Path (Get-Location).Path "$game\$file"),$code,[System.Text.UTF8Encoding]::new($false))
    }
    & blood test "game_$Name"
    if ($LASTEXITCODE -ne 0) { throw 'Generated game test failed' }
    Write-Output "Edit $game\src\main.blood and run blood run game_$Name.main --release"
} finally {
    Pop-Location
}
