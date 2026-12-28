<#
.SYNOPSIS
  Incrementally sync aiCodes changes to the portable aiDeven USB thumb drive.
  Follows small-tasks-first rule: code + DB + configs sync in seconds;
  large models/installers are skipped unless explicitly requested.

.EXAMPLES
  .\scripts\sync_usb.ps1 -Drive G
  .\scripts\sync_usb.ps1 -Drive G -DryRun
  .\scripts\sync_usb.ps1 -Drive G -IncludeModels
#>
param(
    [string]$Drive = "G",
    [switch]$IncludeModels,
    [switch]$IncludeInstallers,
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$DriveLetter = $Drive.TrimEnd(":", "\")
$UsbRoot = "${DriveLetter}:\aiDeven_USB"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$PyExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"

if (-not (Test-Path "${DriveLetter}:\")) {
    throw "Drive ${DriveLetter}:\ is not connected."
}
if (-not (Test-Path $UsbRoot) -and -not $DryRun) {
    New-Item -ItemType Directory -Force -Path "$UsbRoot\app", "$UsbRoot\data", "$UsbRoot\backups", "$UsbRoot\docker", "$UsbRoot\models", "$UsbRoot\installers\wheels" | Out-Null
}

Write-Host "[1/4] Syncing app source -> $UsbRoot\app" -ForegroundColor Cyan
$rcArgs = @(
    $RepoRoot, "$UsbRoot\app", "/E", "/MIR", "/R:2", "/W:1",
    "/XD", ".git", ".venv", "__pycache__", "backups", "reports", "whatsapp_auth", "node_modules", ".idea",
    "/XF", "*.db", "*.db-wal", "*.db-shm", ".env", ".env.local", "tenant_config.json",
    "/NFL", "/NDL", "/NJH", "/NJS", "/NC", "/NS"
)
if ($DryRun) { $rcArgs += "/L" }
robocopy @rcArgs | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy app/ failed with exit code $LASTEXITCODE" }

Write-Host "[2/4] Updating docker configs & runtime settings" -ForegroundColor Cyan
if (-not $DryRun) {
    Copy-Item "$RepoRoot\docker-compose.yml" "$UsbRoot\docker\docker-compose.yml" -Force
    Copy-Item "$RepoRoot\Dockerfile" "$UsbRoot\docker\Dockerfile" -Force
    if (Test-Path "$RepoRoot\tenant_config.json") { Copy-Item "$RepoRoot\tenant_config.json" "$UsbRoot\data\tenant_config.json" -Force }
    if (Test-Path "$RepoRoot\.env") { Copy-Item "$RepoRoot\.env" "$UsbRoot\data\.env" -Force }
}

Write-Host "[3/4] Safe SQLite online backup -> $UsbRoot\data\mau.db" -ForegroundColor Cyan
if (-not $DryRun) {
    $srcDb = Join-Path $RepoRoot "local_ai\mau.db"
    $envFile = Join-Path $RepoRoot ".env"
    if (Test-Path $envFile) {
        $envLine = Get-Content $envFile | Where-Object { $_ -match "^MAU_DB_PATH=(.+)$" } | Select-Object -First 1
        if ($envLine -match "^MAU_DB_PATH=(.+)$") {
            $cand = $Matches[1].Trim().Trim('"').Trim("'")
            if ($cand -and (Test-Path $cand)) { $srcDb = $cand }
        }
    }
    Write-Host "  Active DB source: $srcDb" -ForegroundColor DarkGray
    $dstDb = Join-Path $UsbRoot "data\mau.db"
    $bakDb = Join-Path $UsbRoot ("backups\mau_pre_sync_" + (Get-Date -Format "yyyyMMdd_HHmmss") + ".db")
    if (Test-Path $dstDb) {
        Copy-Item $dstDb $bakDb -Force
    }
    if (Test-Path $srcDb) {
        & $PyExe -c "import sqlite3; s=sqlite3.connect(r'$srcDb', timeout=30.0); d=sqlite3.connect(r'$dstDb'); s.backup(d); d.close(); s.close(); c=sqlite3.connect(r'$dstDb'); ok=c.execute('PRAGMA integrity_check;').fetchone()[0]; cnt=c.execute('SELECT COUNT(*) FROM entities').fetchone()[0]; c.close(); print(f'USB DB integrity={ok}, entities={cnt}'); assert ok=='ok'"
        if ($LASTEXITCODE -ne 0) { throw "SQLite backup/integrity check failed!" }
    }
} else {
    Write-Host "  (DryRun) Would backup previous USB DB and run online SQLite backup."
}

if ($IncludeModels) {
    Write-Host "[4/4] Syncing Ollama models (large copy) -> $UsbRoot\models" -ForegroundColor Yellow
    $mArgs = @("$env:USERPROFILE\.ollama\models", "$UsbRoot\models", "/E", "/R:2", "/W:1", "/NFL", "/NDL", "/NJH", "/NJS", "/NC", "/NS")
    if ($DryRun) { $mArgs += "/L" }
    robocopy @mArgs | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "robocopy models/ failed with exit code $LASTEXITCODE" }
} else {
    Write-Host "[4/4] Skipping models\ (pass -IncludeModels to update large weights)." -ForegroundColor DarkGray
}

if ($IncludeInstallers) {
    Write-Host "[EXTRA] Refreshing cp312 offline wheels -> $UsbRoot\installers\wheels" -ForegroundColor Yellow
    if (-not $DryRun) {
        $reqNoTa = "$env:TEMP\req_no_ta.txt"
        Get-Content "$RepoRoot\requirements.txt" | Where-Object { $_ -notmatch '^ta\b' } | Set-Content $reqNoTa
        pip download --no-input --python-version 3.12 --implementation cp --abi cp312 --platform win_amd64 --only-binary=:all: -r $reqNoTa -d "$UsbRoot\installers\wheels" --quiet
        pip wheel --no-deps "ta>=0.11.0" -w "$UsbRoot\installers\wheels" --quiet
    }
}

Write-Host "[DONE] USB sync complete for ${DriveLetter}:\aiDeven_USB" -ForegroundColor Green
