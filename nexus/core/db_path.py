"""Centralized MAU_DB path resolver honoring MAU_DB_PATH for desktop and USB portable runs."""
from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent


def get_mau_db_path() -> Path:
    """Return the active mau.db path, honoring MAU_DB_PATH if set."""
    env_path = (os.getenv("MAU_DB_PATH") or "").strip()
    if env_path:
        return Path(env_path)
    return ROOT_DIR / "local_ai" / "mau.db"
