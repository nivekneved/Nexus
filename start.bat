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

echo [1/2] Launching FastAPI Sovereign Server on http://127.0.0.1:8000 ...
start /b "" "%PY%" start.py

echo [2/2] Opening Sovereign Command Center in browser...
timeout /t 2 /nobreak >nul
start "" http://127.0.0.1:8000

echo aiDeven is running in the background. Press any key to close this launcher window...
pause >nul
