#!/usr/bin/env python3
"""1-click launcher for aiDeven (Unified FastAPI server on 127.0.0.1:8000)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import uvicorn
try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(*_args, **_kwargs) -> bool:
        return False

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


if __name__ == "__main__":
    host = os.getenv("AIDEVEN_HOST", "127.0.0.1")
    port = int(os.getenv("AIDEVEN_PORT", "8000"))
    print(f"Launching aiDeven Sovereign Command Center at http://{host}:{port}")
    uvicorn.run("nexus.server:app", host=host, port=port, reload=True, reload_dirs=[str(ROOT / "nexus"), str(ROOT / "copilot"), str(ROOT / "skills")])
