# Installs the pinned toolchain on a clean Windows machine with Visual Studio and
# LLVM, as CI does. Every download is checked against a hash in this file.
#
#   . .\scripts\ci-setup.ps1              Blood, SDL3 and the Visual Studio environment
#   . .\scripts\ci-setup.ps1 -System      also what needs an administrator: SDL3.dll in System32,
#                                         because `blood test` hides PATH from the tests, and a
#                                         Vulkan driver that draws on the processor.
#                                         Only for a machine that is thrown away afterwards
#   . .\scripts\ci-setup.ps1 -Driver      only that driver, to try a package without any developer tools
#
# CACHE is the folder that CI keeps between runs.
param([switch]$System, [switch]$Driver)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$cache = if ($env:CACHE) { $env:CACHE } else { "$env:LOCALAPPDATA\vena-ci" }
New-Item -ItemType Directory -Force $cache | Out-Null
$root = Split-Path $PSScriptRoot

function Fetch($file, $url, $hash) {
    $to = Join-Path $cache $file
    if (!(Test-Path $to)) { Invoke-WebRequest $url -OutFile "$to.part" -MaximumRetryCount 3; Move-Item "$to.part" $to }
    if ((Get-FileHash $to -Algorithm SHA256).Hash -ne $hash) { Remove-Item $to; throw "Wrong hash for $file" }
    $to
}

function Add-Driver {
    $loader = Fetch 'VulkanRT-1.4.370.0.zip' 'https://sdk.lunarg.com/sdk/download/1.4.370.0/windows/VulkanRT-X64-1.4.370.0-Components.zip' `
        'c6da9e9a9cd77302e93fa4d1c5e1bbe7587abad80108d5dbebebe0d9ee9dd82f'
    $mesa = Fetch 'lavapipe-26.2.4.zip' 'https://github.com/jakoch/rasterizers/releases/download/20261006/lavapipe-x64-26.2.4.zip' `
        'dd6d69c0df698bacf6633711912e8eb1cf6e70b2796d46240c7ee3708e27a438'
    Expand-Archive $loader "$cache\vulkan" -Force
    Expand-Archive $mesa "$cache\lavapipe" -Force
    $dll = Get-ChildItem "$cache\vulkan" -Recurse -Filter vulkan-1.dll | Where-Object FullName -Match 'x64' | Select-Object -First 1
    $env:VULKAN_LOADER = $dll.DirectoryName
    $env:PATH = "$env:VULKAN_LOADER;$env:PATH"
    $icd = "$cache\lavapipe\lvp_icd.json"
    @{ file_format_version = '1.0.1'; ICD = @{ library_path = "$cache\lavapipe\bin\vulkan_lvp.dll"; api_version = '1.4.0' } } |
        ConvertTo-Json | Set-Content $icd
    # The loader ignores VK_DRIVER_FILES for an administrator, which CI runs as.
    New-Item 'HKLM:\SOFTWARE\Khronos\Vulkan\Drivers' -Force | Out-Null
    New-ItemProperty 'HKLM:\SOFTWARE\Khronos\Vulkan\Drivers' $icd -PropertyType DWord -Value 0 -Force | Out-Null
}
if ($Driver) {
    Add-Driver
    if ($env:GITHUB_ENV) { Add-Content $env:GITHUB_ENV "VULKAN_LOADER=$env:VULKAN_LOADER" }
    return
}

$pin = [regex]::Match((Get-Content -Raw "$root\workspace.blood"), 'toolchain: *"([^"]*)"').Groups[1].Value
if ($pin -ne '0.0.26') { throw "No hash for Blood $pin in scripts/ci-setup.ps1" }
$hash = '99ce754484151e748bb0a02d67c5e2889c25ba56f1b1a805a28bc4d96d3f3cbb'
$name = "blood-$pin-windows-x86_64.zip"
$archive = Fetch $name "https://github.com/anomalyco/blood/releases/download/v$pin/$name" $hash
$installer = Fetch "install-$pin.ps1" "https://raw.githubusercontent.com/anomalyco/blood/v$pin/tools/install/install.ps1" `
    '1c80c4dfb0140b60b75ca2821d3651321e045806b4325b7913be9db40be9d156'
Set-Content "$cache\SHA256SUMS.txt" "$hash  $name"
$blood = "$env:LOCALAPPDATA\Programs\Blood"
& $installer -Version $pin -ArchivePath $archive -ChecksumsPath "$cache\SHA256SUMS.txt" -InstallRoot $blood -NoPathUpdate

$sdl = Fetch 'SDL3-devel-3.4.22-VC.zip' 'https://github.com/libsdl-org/SDL/releases/download/release-3.4.22/SDL3-devel-3.4.22-VC.zip' `
    '8e2abf2c6a0d91593b1cc9af6da5368f916da7fc8defae1bb1921247ba30954b'
Expand-Archive $sdl "$cache\sdl" -Force
$env:SDL3_WINDOWS_SDK = "$cache\sdl\SDL3-3.4.22"

# The linker finds Windows' own libraries through the Visual Studio environment.
$studio = & "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -property installationPath
& "$studio\Common7\Tools\Launch-VsDevShell.ps1" -Arch amd64 -HostArch amd64 -SkipAutomaticLocation | Out-Null
$env:PATH = "$blood\bin;$env:SDL3_WINDOWS_SDK\lib\x64;$env:PATH"
$env:LIB = "$env:SDL3_WINDOWS_SDK\lib\x64;$env:LIB"

if ($System) {
    Copy-Item "$env:SDL3_WINDOWS_SDK\lib\x64\SDL3.dll" "$env:SystemRoot\System32"
    Add-Driver
}
if ($env:GITHUB_ENV) {
    foreach ($key in 'PATH', 'LIB', 'INCLUDE', 'SDL3_WINDOWS_SDK') { Add-Content $env:GITHUB_ENV "$key=$([Environment]::GetEnvironmentVariable($key))" }
}
blood --version
clang --version
