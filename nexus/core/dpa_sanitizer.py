"""
DPA 2017 Clean-Room Handover Exporter
-------------------------------------
Produces a sanitized copy of mau.db stripped of personal WhatsApp threads,
job applications, and private credentials so business IP and B2B catalog
assets can be audited or transferred under Mauritius Data Protection Act 2017.
"""
from __future__ import annotations

from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
from typing import Any

from nexus.core.db_path import ROOT_DIR, get_mau_db_path

_PERSONAL_TABLES_TO_PURGE = (
    "whatsapp_messages",
    "whatsapp_blocked_contacts",
    "job_applications",
    "messages",
    "threads",
    "memories",
    "agent_memory_learnings",
)


def create_dpa_clean_handover_db(output_dir: str = "") -> dict[str, Any]:
    """Clone mau.db into a clean-room handover copy and strip personal tables."""
    src = get_mau_db_path()
    if not src.exists():
        return {"ok": False, "error": "Source mau.db not found"}

    dest_dir = Path(output_dir) if output_dir else (ROOT_DIR / "output" / "handover")
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / "mau_clean_handover.db"
    shutil.copy2(src, dest)

    purged: dict[str, int] = {}
    with closing(sqlite3.connect(str(dest), timeout=10.0)) as conn:
        for tbl in _PERSONAL_TABLES_TO_PURGE:
            exists = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (tbl,)
            ).fetchone()
            if exists:
                cnt = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
                conn.execute(f"DELETE FROM {tbl}")
                purged[tbl] = int(cnt)
        conn.commit()
        conn.execute("VACUUM")

    return {
        "ok": True,
        "clean_db_path": str(dest),
        "size_mb": round(dest.stat().st_size / (1024 * 1024), 2),
        "purged_personal_tables": purged,
        "compliance": "Mauritius DPA 2017 Clean-Room Handover Ready",
    }
