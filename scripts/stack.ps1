param(
    [Parameter(Position = 0)]
    [ValidateSet("up", "down", "restart", "status", "logs", "health", "backup")]
    [string]$Action = "status"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Push-Location $Root
try {
    switch ($Action) {
        "up"      { docker compose up -d }
        "down"    { docker compose down }
        "restart" { docker compose restart }
        "status"  { docker compose ps }
        "logs"    { docker compose logs -f --tail 50 }
        "health"  { Invoke-RestMethod "http://127.0.0.1:8000/api/health" -TimeoutSec 5 | ConvertTo-Json -Depth 4 }
        "backup"  {
            $stamp = Get-Date -Format "yyyyMMdd_HHmmss"
            $dest = Join-Path $Root "backups\mau_$stamp.db"
            New-Item -ItemType Directory -Force -Path (Split-Path $dest) | Out-Null
            & "$Root\.venv\Scripts\python.exe" -c "import sqlite3; src=sqlite3.connect('local_ai/mau.db'); dst=sqlite3.connect(r'$dest'); src.backup(dst); dst.close(); src.close(); print('Backed up to $dest')"
        }
    }
} finally {
    Pop-Location
}
