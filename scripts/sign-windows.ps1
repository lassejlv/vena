# The two halves around Azure Artifact Signing, which signs in between. Used by
# the release workflow on a Windows machine, see docs/release.md.
#
#   sign-windows.ps1 -Open PACKAGE     looks for the credentials and unpacks the package into build\sign
#   sign-windows.ps1 -Close PACKAGE    checks the signatures and packs it again
#
# The name on the certificate is never printed.
param([string]$Open, [string]$Close)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
$stage = 'build\sign'
if ($Open) {
    $keys = 'WINDOWS_CERTIFICATE_NAME', 'AZURE_TENANT_ID', 'AZURE_CLIENT_ID', 'AZURE_CLIENT_SECRET', 'AZURE_SIGNING_ENDPOINT', 'AZURE_SIGNING_ACCOUNT', 'AZURE_SIGNING_PROFILE'
    $missing = @($keys | Where-Object { ![Environment]::GetEnvironmentVariable($_) })
    if ($missing.Count -eq $keys.Count) {
        Write-Output "UNSIGNED: there are no Azure credentials, so $(Split-Path $Open -Leaf) stays as it is. Windows warns whoever opens it."
        exit
    }
    if ($missing) { throw "Not signed. These are missing: $missing" }
    if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
    Expand-Archive -LiteralPath $Open $stage
    if ($env:GITHUB_OUTPUT) { Add-Content $env:GITHUB_OUTPUT 'sign=yes' }
    Write-Output 'Unpacked. Vigil.exe is next.'
    exit
}
if (!$Close) { throw 'Use scripts\sign-windows.ps1 -Open PACKAGE or -Close PACKAGE' }
$signature = Get-AuthenticodeSignature "$stage\Vigil\Vigil.exe"
if ($signature.Status -ne 'Valid') { throw "Vigil.exe is not signed: $($signature.Status)" }
if (!$signature.TimeStamperCertificate) { throw 'The signature has no timestamp, so it would end with the certificate' }
$signed = $Close -replace '-unsigned', ''
Compress-Archive -LiteralPath "$stage\Vigil" -DestinationPath $signed -Force
Remove-Item $Close, "$Close.sha256"
$hash = (Get-FileHash $signed -Algorithm SHA256).Hash.ToLower()
[IO.File]::WriteAllText((Join-Path (Resolve-Path (Split-Path $signed)) "$(Split-Path $signed -Leaf).sha256"), "$hash  $(Split-Path $signed -Leaf)`n")
Write-Output "Signed: $(Split-Path $signed -Leaf)"
