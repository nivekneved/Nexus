@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    set PY=.venv\Scripts\python.exe
) else (
    set PY=python
)
echo Starting aiDeven Unified Command Center on http://127.0.0.1:8000 ...
start "" http://127.0.0.1:8000
"%PY%" start.py
