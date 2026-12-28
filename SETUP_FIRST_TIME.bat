@echo off
setlocal enabledelayedexpansion

REM aiDeven — Idempotent First-Time Laptop Setup (.bat Launcher)
REM Detects what is already installed (all / partial / none) and skips working steps.

set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"
cd /d "%APP_DIR%"

echo ================================================================
echo   aiDeven — First-Time Laptop Setup (Smart Idempotent Check)
echo ================================================================

echo "%APP_DIR%" | findstr /i "OneDrive" >nul
if not errorlevel 1 (
    echo [WARNING] This folder is inside OneDrive.
    echo           Keep MAU_DB_PATH outside OneDrive: %LOCALAPPDATA%\aiDeven\mau.db
    echo.
)

REM --- Software Inventory (shows OK / MISSING for every tool) ---
set "MISSING_REQ=0"
set "PY_CMD="
echo [1/5] Scanning already-installed software...

where py >nul 2>&1
if not errorlevel 1 (
    py -3.12 -c "import sys" >nul 2>&1
    if not errorlevel 1 set "PY_CMD=py -3.12"
)
if not defined PY_CMD (
    where python >nul 2>&1
    if not errorlevel 1 (
        python -c "import sys; raise SystemExit(0 if sys.version_info[:2]==(3,12) else 1)" >nul 2>&1
        if not errorlevel 1 set "PY_CMD=python"
    )
)
if defined PY_CMD (
    for /f "delims=" %%v in ('%PY_CMD% --version 2^>^&1') do echo   [OK]      Python 3.12  - %%v  (SKIP install)
) else (
    echo   [MISSING] Python 3.12  - https://www.python.org/downloads/release/python-31210/
    echo             (CHECK "Add python.exe to PATH" during install)
    set "MISSING_REQ=1"
)

where ollama >nul 2>&1
if not errorlevel 1 (
    for /f "delims=" %%v in ('ollama --version 2^>^&1') do echo   [OK]      Ollama       - %%v  (SKIP install)
) else (
    echo   [MISSING] Ollama       - Optional local AI: https://ollama.com/download/windows
)

where node >nul 2>&1
if not errorlevel 1 (
    for /f "delims=" %%v in ('node --version 2^>^&1') do echo   [OK]      Node.js      - %%v  (SKIP install)
) else (
    echo   [MISSING] Node.js      - Optional WhatsApp bridge: https://nodejs.org/en/download
)

where git >nul 2>&1
if not errorlevel 1 (
    for /f "delims=" %%v in ('git --version 2^>^&1') do echo   [OK]      Git          - %%v  (SKIP install)
) else (
    echo   [MISSING] Git          - Optional updates: https://git-scm.com/download/win
)

if "!MISSING_REQ!"=="1" (
    echo.
    echo [ACTION REQUIRED] Install the required missing software above, then re-run SETUP_FIRST_TIME.bat.
    pause
    exit /b 1
)

REM --- Port 8000 conflict check ---
netstat -ano | findstr ":8000 " | findstr "LISTENING" >nul 2>&1
if not errorlevel 1 (
    echo.
    echo [WARNING] Port 8000 is already occupied. Close existing aiDeven windows before starting.
    netstat -ano | findstr ":8000 " | findstr "LISTENING"
)

REM --- Virtual Environment (.venv): reuse if healthy ---
echo.
if exist "%APP_DIR%\.venv\Scripts\python.exe" (
    echo [2/5] [OK] Existing .venv found - reusing (SKIP create).
) else (
    echo [2/5] Creating virtual environment (.venv)...
    %PY_CMD% -m venv "%APP_DIR%\.venv"
    if errorlevel 1 (
        echo [ERROR] Failed to create .venv.
        pause
        exit /b 1
    )
)

REM --- Dependencies: skip pip install if core packages already import ---
"%APP_DIR%\.venv\Scripts\python.exe" -c "import fastapi, uvicorn, httpx, sqlalchemy" >nul 2>&1
if not errorlevel 1 (
    echo [3/5] [OK] Core Python dependencies already installed (SKIP pip install).
) else (
    echo [3/5] Installing missing dependencies from requirements.txt...
    "%APP_DIR%\.venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>&1
    "%APP_DIR%\.venv\Scripts\python.exe" -m pip install -r "%APP_DIR%\requirements.txt"
    if errorlevel 1 (
        echo [ERROR] Dependency installation failed. Check internet/proxy/antivirus.
        pause
        exit /b 1
    )
)

REM --- Run preflight summary & launch interactive wizard ---
echo [4/5] Running Python preflight check...
"%APP_DIR%\.venv\Scripts\python.exe" "%APP_DIR%\scripts\first_run_setup.py" --check
if errorlevel 1 (
    echo [WARNING] Preflight check returned warnings - continuing to wizard.
)

echo [5/5] Launching first-run setup wizard...
"%APP_DIR%\.venv\Scripts\python.exe" "%APP_DIR%\scripts\first_run_setup.py"
if errorlevel 1 (
    echo [ERROR] Setup wizard exited with errors.
    pause
    exit /b 1
)

echo.
echo [DONE] To start aiDeven later, run:
echo        "%APP_DIR%\.venv\Scripts\python.exe" "%APP_DIR%\start.py"
echo        Then open: http://127.0.0.1:8000/#ws-settings
pause
exit /b 0
