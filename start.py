#!/usr/bin/env python3
"""1-click launcher for aiDeven (Unified FastAPI server on 127.0.0.1:8000)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Auto-detect and switch to .venv Python if available and not already using it
venv_python = ROOT / ".venv" / "Scripts" / "python.exe"
if venv_python.exists() and Path(sys.executable).resolve() != venv_python.resolve():
    os.execv(str(venv_python), [str(venv_python)] + sys.argv)

import uvicorn
try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(*_args, **_kwargs) -> bool:
        return False

load_dotenv(ROOT / ".env")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


if __name__ == "__main__":
    host = os.getenv("AIDEVEN_HOST", "127.0.0.1")
    port = int(os.getenv("AIDEVEN_PORT", "8000"))
    is_prod = os.getenv("AIDEVEN_PROD", "0") == "1"
    dev_reload = (not is_prod) and (os.getenv("AIDEVEN_DEV_RELOAD", "0") == "1")
    print(f"Launching aiDeven Sovereign Command Center at http://{host}:{port} ({'PROD' if is_prod else 'DEV'}{', reload' if dev_reload else ''})")
    uvicorn.run(
        "nexus.server:app",
        host=host,
        port=port,
        reload=dev_reload,
        reload_dirs=[str(ROOT / "nexus"), str(ROOT / "copilot"), str(ROOT / "skills"), str(ROOT / "local_ai"), str(ROOT / "addons")] if dev_reload else None,
        access_log=not is_prod,
    )
