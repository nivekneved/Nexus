"""Skill: human_operating_manual — Query The Human Operating Manual in mau.db."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
MAU_DB = ROOT_DIR / "local_ai" / "mau.db"


def search_human_manual(query: str = "", limit: int = 8) -> dict[str, Any]:
    """Search The Human Operating Manual entries stored in mau.db."""
    if not MAU_DB.exists():
        return {"ok": False, "error": "mau.db not found", "entries": []}
    lim = max(1, min(int(limit), 25))
    q = (query or "").strip()
    with closing(sqlite3.connect(str(MAU_DB))) as conn:
        conn.row_factory = sqlite3.Row
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "human_operating_manual" not in tables:
            return {"ok": True, "count": 0, "entries": []}
        if q:
            rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM human_operating_manual WHERE human_operating_manual MATCH ? LIMIT ?",
                    (q, lim),
                ).fetchall()
            ]
        else:
            rows = [dict(r) for r in conn.execute("SELECT * FROM human_operating_manual LIMIT ?", (lim,)).fetchall()]
    return {"ok": True, "query": q, "count": len(rows), "entries": rows}


TOOLS = {
    "search_human_manual": search_human_manual,
}
