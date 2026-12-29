# Generate frontend/public/.well-known/assetlinks.json for the Android TWA.
# Get the SHA-256 fingerprint from PWABuilder or:
#   keytool -list -v -keystore release.jks -alias tamir
#
#   powershell -ExecutionPolicy Bypass -File deploy\make-assetlinks.ps1 `
#     -PackageName ir.tamirgah.app -Sha256 "AA:BB:CC:..."
param(
    [Parameter(Mandatory = $true)][string]$PackageName,
    [Parameter(Mandatory = $true)][string]$Sha256,
    [string]$Out = (Join-Path (Split-Path -Parent $PSScriptRoot) "frontend\public\.well-known\assetlinks.json")
)

$ErrorActionPreference = "Stop"

if ($PackageName -notmatch '^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z][a-zA-Z0-9_]*)+$') {
    throw "Invalid Android package name: $PackageName (example: ir.tamirgah.app)"
}

$fp = ($Sha256 -replace '(?i)^SHA256:\s*', '' -replace '\s', '').ToUpper()
if ($fp -notmatch '^([0-9A-F]{2}:){31}[0-9A-F]{2}$') {
    throw "Invalid SHA-256 fingerprint. Expected 32 colon-separated hex pairs."
}

$json = @"
[
  {
    "relation": ["delegate_permission/common.handle_all_urls"],
    "target": {
      "namespace": "android_app",
      "package_name": "$PackageName",
      "sha256_cert_fingerprints": [
        "$fp"
      ]
    }
  }
]
"@

$dir = Split-Path -Parent $Out
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$utf8 = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($Out, $json, $utf8)

Write-Host "Wrote $Out"
Write-Host "Package: $PackageName"
Write-Host "SHA-256: $fp"
Write-Host ""
Write-Host "Next: cd frontend; npm run build; then re-upload frontend/dist (or run deploy\package.ps1)."
Write-Host "Verify after deploy: curl -i https://YOUR_DOMAIN/.well-known/assetlinks.json"
