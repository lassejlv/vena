# The Windows checks that need no window: the tests, the native build, and the
# games drawn on a software Vulkan driver against the stored frames.
# Run scripts/ci-setup.ps1 -System in the same shell first.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
function Check($what) { if ($LASTEXITCODE -ne 0) { throw "$what failed with $LASTEXITCODE" } }

$env:BLOOD_NO_VERDICT_CACHE = '1'
# Whole games are played in the tests, and this machine may take its time.
$env:BLOOD_TEST_TIMEOUT_MS = '120000'
blood test --release --offline
Check 'Tests'

.\scripts\windows.ps1 -SdlRoot $env:SDL3_WINDOWS_SDK
blood build review.main --release --opt 3 -o build\vena-review.exe
Check 'Building the review tool'

# The same as in scripts/review.sh.
$env:GALLIVM_PERF = 'no_brilinear,no_rho_approx,no_quad_lod,no_aos_sampling'
New-Item -ItemType Directory -Force build\review | Out-Null
$games = 'build\windows-x64'
& "$games\Vena.exe" --check-typing
Check 'Typing'
& "$games\Lab.exe" --demo --time 2.15 --snapshot build/review/impact.png
Check 'Lab'
foreach ($path in @(
        @('Vena', 'assets/review/beacon', @()),
        @('Vena', 'assets/review/panels', @('--scene', 'panels')),
        @('Relay', 'examples/relay/review/solar-pass', @('--demo')),
        @('Relay', 'examples/relay/review/title', @()),
        @('Trail', 'examples/trail/review/quarry', @('--demo')),
        @('Vigil', 'examples/vigil/review/ruin', @('--demo')),
        @('Vigil', 'examples/vigil/review/cistern', @('--demo', '--chapter', 'cistern')),
        @('Vigil', 'examples/vigil/review/crown', @('--demo', '--chapter', 'crown')),
        @('Vigil', 'examples/vigil/review/title', @('--screen', 'title')),
        @('Vigil', 'examples/vigil/review/paused', @('--screen', 'paused')),
        @('Vigil', 'examples/vigil/review/credits', @('--screen', 'credits')))) {
    $game, $at, $options = $path
    $out = "build/review/$game-$(Split-Path $at -Leaf)"
    & "$games\$game.exe" @options --review "$at.path" --review-out $out --review-quality high | Out-Null
    Check $game
    .\build\vena-review.exe compare "$at.path" $at $out
    Check "$game against its stored frames"
}

# A game outside the repository, built and started from its package.
.\scripts\outside.ps1 -SdlRoot $env:SDL3_WINDOWS_SDK
