"""
1-Click Windows 11 Standalone Distribution Builder for aiDeven.
Compiles executable with PyInstaller.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

print("=================================================================")
print("📦 COMPILING AIDEVEN STANDALONE WINDOWS 11 EXECUTABLE")
print("=================================================================\n")

proc = subprocess.run(["pyinstaller", "aiDeven.spec"], capture_output=True, text=True, shell=True)
if proc.returncode == 0:
    print("✓ Standalone Windows Executable compiled successfully in dist/aiDeven/")
else:
    print("PyInstaller Build Note:", proc.stdout or proc.stderr)

print("=================================================================")
