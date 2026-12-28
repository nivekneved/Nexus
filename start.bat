@echo off
cd /d "%~dp0"
title aiDeven Sovereign Command Center
echo ========================================================
echo   AIDEVEN SOVEREIGN ENTERPRISE OPERATING SYSTEM
echo   Karuna Deven Pawaray (100% Data Sovereignty)
echo ========================================================

if exist ".venv\Scripts\python.exe" (
    set PY=.venv\Scripts\python.exe
) else (
    set PY=python
)

echo [1/2] Checking / Launching FastAPI Sovereign Server on http://127.0.0.1:8000 ...
powershell -NoProfile -Command "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/api/health' -TimeoutSec 2 -UseBasicParsing; if ($r.StatusCode -eq 200) { exit 0 } } catch {}; exit 1"
if %ERRORLEVEL% NEQ 0 (
    start /b "" "%PY%" start.py
)

echo [2/2] Waiting for server readiness before opening browser...
powershell -NoProfile -Command "$ready = $false; for ($i = 0; $i -lt 30; $i++) { try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/api/health' -TimeoutSec 2 -UseBasicParsing; if ($r.StatusCode -eq 200) { $ready = $true; break } } catch {}; Start-Sleep -Seconds 1 }; if (-not $ready) { Write-Host '[WARN] Server took longer than 30s to respond.' }"
start "" http://127.0.0.1:8000

echo aiDeven is running in the background. Press any key to close this launcher window...
pause >nul
