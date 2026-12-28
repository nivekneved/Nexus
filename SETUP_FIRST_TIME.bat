@echo off
setlocal enabledelayedexpansion

REM aiDeven — Idempotent First-Time Laptop Setup (.bat Launcher)
REM All configuration, key guides, and preflight logic live in Python / #ws-settings.

set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"
cd /d "%APP_DIR%"

echo ================================================================
echo   aiDeven — First-Time Laptop Setup
echo ================================================================

echo "%APP_DIR%" | findstr /i "OneDrive" >nul
if not errorlevel 1 (
    echo [WARNING] This folder is inside OneDrive.
    echo           When prompted for MAU_DB_PATH, keep the suggested path
    echo           outside OneDrive (e.g. %LOCALAPPDATA%\aiDeven\mau.db).
    echo.
)

REM 1. Locate Python 3.12 (prefer py launcher to avoid Microsoft Store stub)
set "PY_CMD="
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
if not defined PY_CMD (
    echo [ERROR] Python 3.12 (64-bit) was not found.
    echo         1. Download: https://www.python.org/downloads/release/python-31210/
    echo         2. Run installer and CHECK "Add python.exe to PATH".
    echo         3. Re-run SETUP_FIRST_TIME.bat.
    pause
    exit /b 1
)

echo [1/5] Using Python: %PY_CMD%

REM 2. Warn if port 8000 is already occupied
netstat -ano | findstr ":8000 " | findstr "LISTENING" >nul 2>&1
if not errorlevel 1 (
    echo [WARNING] Port 8000 is already in use by another process.
    echo           Close existing aiDeven windows before starting a new server.
    netstat -ano | findstr ":8000 " | findstr "LISTENING"
    echo.
)

REM 3. Create virtual environment if missing
if not exist "%APP_DIR%\.venv\Scripts\python.exe" (
    echo [2/5] Creating virtual environment (.venv)...
    %PY_CMD% -m venv "%APP_DIR%\.venv"
    if errorlevel 1 (
        echo [ERROR] Failed to create .venv.
        pause
        exit /b 1
    )
) else (
    echo [2/5] Existing .venv found. Reusing.
)

REM 4. Install / verify Python dependencies
echo [3/5] Installing requirements.txt...
"%APP_DIR%\.venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>&1
"%APP_DIR%\.venv\Scripts\python.exe" -m pip install -r "%APP_DIR%\requirements.txt"
if errorlevel 1 (
    echo [ERROR] Dependency installation failed.
    echo         Check your internet connection, proxy/antivirus, or firewall.
    pause
    exit /b 1
)

REM 5. Optional software check + launch interactive first-run wizard
echo [4/5] Checking optional tools...
where ollama >nul 2>&1
if errorlevel 1 (
    echo         Ollama not found (optional local AI): https://ollama.com/download/windows
) else (
    echo         Ollama found.
)
where node >nul 2>&1
if errorlevel 1 (
    echo         Node.js not found (optional WhatsApp bridge): https://nodejs.org/en/download
) else (
    echo         Node.js found.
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
