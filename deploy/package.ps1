# Build a deployment archive for the Linux server (run on Windows, from anywhere).
#   powershell -ExecutionPolicy Bypass -File deploy\package.ps1
# Output: $env:USERPROFILE\tamir-deploy.tar.gz
#
# Includes the built frontend (frontend/dist) and a data.json export of the
# current SQLite data (imported automatically by deploy/bootstrap.sh).
# Excludes venv, node_modules, local DB, backups, staticfiles and server media.
param(
    [string]$Out = (Join-Path $env:USERPROFILE "tamir-deploy.tar.gz"),
    [switch]$SkipData
)

$ErrorActionPreference = "Stop"
$app = Split-Path -Parent $PSScriptRoot
$python = Join-Path $app "backend\venv\Scripts\python.exe"
$dataJson = Join-Path $app "backend\data.json"

Push-Location $app
try {
    if (-not (Test-Path "frontend\dist\index.html")) {
        throw "frontend/dist is missing. Run: cd frontend; npm ci; npm run build"
    }

    if (Test-Path $dataJson) { Remove-Item -LiteralPath $dataJson -Force }

    if (-not $SkipData) {
        if (-not (Test-Path $python)) { throw "backend/venv not found: $python" }
        $env:PYTHONUTF8 = "1"
        & $python "backend\manage.py" dumpdata --natural-foreign --natural-primary `
            --exclude contenttypes --exclude auth.permission --exclude sessions `
            --indent 2 --output $dataJson
        if ($LASTEXITCODE -ne 0) { throw "dumpdata failed" }
        Write-Host "Data export: $dataJson"
    }

    if (Test-Path $Out) { Remove-Item -LiteralPath $Out -Force }

    $parent = Split-Path -Parent $app
    $leaf = Split-Path -Leaf $app
    tar -czf $Out `
        --exclude="$leaf/backend/venv" `
        --exclude="$leaf/backend/db.sqlite3" `
        --exclude="$leaf/backend/import.sqlite3" `
        --exclude="$leaf/backend/backups" `
        --exclude="$leaf/backend/staticfiles" `
        --exclude="$leaf/backend/media" `
        --exclude="$leaf/backend/.env" `
        --exclude="$leaf/backend/.env.production" `
        --exclude="$leaf/frontend/.env.production" `
        --exclude="$leaf/frontend/.env" `
        --exclude="$leaf/frontend/node_modules" `
        --exclude="$leaf/.git" `
        --exclude="$leaf/.vscode" `
        --exclude="*/__pycache__" `
        --exclude="*.pyc" `
        --exclude="*/.pytest_cache" `
        --exclude="*.log" `
        -C $parent $leaf
    if ($LASTEXITCODE -ne 0) { throw "tar failed" }

    Get-Item $Out | Select-Object FullName, Length
    Write-Host ""
    Write-Host "Upload from an Iranian IP:"
    Write-Host "  pscp -P 9011 `"$Out`" root@203.0.113.10:/srv/"
    Write-Host "Then on the server:"
    Write-Host "  mkdir -p /srv/tamir && tar -xzf /srv/$(Split-Path -Leaf $Out) -C /srv"
    Write-Host "  bash /srv/tamir/deploy/bootstrap.sh yourdomain.com you@email.com"
}
finally {
    if (Test-Path $dataJson) { Remove-Item -LiteralPath $dataJson -Force }
    Pop-Location
}
