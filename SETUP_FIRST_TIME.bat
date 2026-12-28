@echo off
setlocal enabledelayedexpansion

REM aiDeven — Idempotent First-Time Laptop Setup (Windows)
REM Keep this wrapper thin; all config logic lives in scripts\first_run_setup.py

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
    echo [ERROR] Python 3.12 was not found on PATH.
    echo         Install Python 3.12 (64-bit) with "Add python.exe to PATH", then re-run this script.
    pause
    exit /b 1
)

echo [1/4] Using Python: %PY_CMD%

REM 2. Create virtual environment if missing
if not exist "%APP_DIR%\.venv\Scripts\python.exe" (
    echo [2/4] Creating virtual environment (.venv)...
    %PY_CMD% -m venv "%APP_DIR%\.venv"
    if errorlevel 1 (
        echo [ERROR] Failed to create .venv.
        pause
        exit /b 1
    )
) else (
    echo [2/4] Existing .venv found. Reusing.
)

REM 3. Install / verify Python dependencies
echo [3/4] Installing requirements.txt...
"%APP_DIR%\.venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>&1
"%APP_DIR%\.venv\Scripts\python.exe" -m pip install -r "%APP_DIR%\requirements.txt"
if errorlevel 1 (
    echo [ERROR] Dependency installation failed. Check network or requirements.txt.
    pause
    exit /b 1
)

REM 4. Launch interactive first-run setup wizard
echo [4/4] Launching first-run setup wizard...
"%APP_DIR%\.venv\Scripts\python.exe" "%APP_DIR%\scripts\first_run_setup.py"
if errorlevel 1 (
    echo [ERROR] Setup wizard exited with errors.
    pause
    exit /b 1
)

echo.
echo [DONE] To start aiDeven later, run:
echo        "%APP_DIR%\.venv\Scripts\python.exe" "%APP_DIR%\start.py"
pause
exit /b 0
