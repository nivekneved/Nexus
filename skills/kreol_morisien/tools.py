"""Skill 12: kreol_morisien — Bidirectional Mauritian Kreol FTS5 Dictionary & Trilingual Context Grounder."""

from __future__ import annotations

import re
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
MAU_DB = ROOT_DIR / "local_ai" / "mau.db"

KREOL_MARKERS = {
    "bonzour", "ki", "kuma", "kouma", "mo", "to", "li", "nou", "nu", "zot",
    "bann", "finn", "inn", "ti", "pe", "pu", "pou", "ena", "pena", "akoz",
    "kifer", "kot", "dimoun", "dimunn", "travay", "kas", "larzan", "moris",
    "morisien", "kreol", "fer", "kapav", "bizin", "pa", "dan", "lor", "avek", "ar",
}


def is_kreol_text(text: str) -> bool:
    """Detect whether a user message is written in Mauritian Kreol or asks for Kreol."""
    low = text.lower()
    if "kreol" in low or "creole" in low or "morisien" in low:
        return True
    tokens = set(re.findall(r"[a-zà-ÿ]{2,}", low))
    return len(tokens & KREOL_MARKERS) >= 2


def lookup_kreol(query: str, limit: int = 10) -> dict[str, Any]:
    """Instant bidirectional Mauritian Kreol <-> English dictionary lookup (SQLite FTS5)."""
    q = query.strip()
    if not q or not MAU_DB.exists():
        return {"ok": True, "query": q, "count": 0, "entries": []}

    lim = max(1, min(int(limit), 25))
    tokens = [t for t in re.findall(r"[A-Za-zÀ-ÿ0-9]{2,}", q)][:8]
    fts_q = " OR ".join(f'"{t}"' for t in tokens)

    with closing(sqlite3.connect(str(MAU_DB))) as conn:
        conn.row_factory = sqlite3.Row
        exact = conn.execute(
            "SELECT headword, etymology, meaning_en, examples FROM kreol_dict WHERE lower(headword) LIKE ? LIMIT ?;",
            (f"{q.lower()}%", lim),
        ).fetchall()
        results = [dict(r) for r in exact]
        seen = {r["headword"].lower() for r in results}

        if len(results) < lim and fts_q:
            fts_rows = conn.execute(
                """
                SELECT k.headword, k.etymology, k.meaning_en, k.examples
                FROM kreol_dict_fts
                JOIN kreol_dict k ON k.id = kreol_dict_fts.rowid
                WHERE kreol_dict_fts MATCH ?
                ORDER BY bm25(kreol_dict_fts) LIMIT ?;
                """,
                (fts_q, lim),
            ).fetchall()
            for r in fts_rows:
                d = dict(r)
                if d["headword"].lower() not in seen:
                    seen.add(d["headword"].lower())
                    results.append(d)
                if len(results) >= lim:
                    break

    return {"ok": True, "query": q, "count": len(results), "entries": results}


def ground_kreol_context(user_text: str, limit: int = 8) -> dict[str, Any]:
    """Extract matching Mauritian Kreol dictionary entries to ground trilingual AI responses."""
    res = lookup_kreol(user_text, limit=limit)
    lines = [
        f"- {e['headword']}: {e['meaning_en']}" + (f" (Ex: {e['examples'][:120]})" if e.get("examples") else "")
        for e in res["entries"]
    ]
    return {
        "ok": True,
        "detected_kreol": is_kreol_text(user_text),
        "matches": res["count"],
        "glossary_block": "\n".join(lines),
    }


def kreol_stats() -> dict[str, Any]:
    """Return count of assimilated Mauritian Kreol dictionary entries."""
    if not MAU_DB.exists():
        return {"ok": False, "entries": 0}
    with closing(sqlite3.connect(str(MAU_DB))) as conn:
        tot = conn.execute("SELECT count(*) FROM kreol_dict;").fetchone()[0]
        with_ex = conn.execute("SELECT count(*) FROM kreol_dict WHERE length(examples) > 5;").fetchone()[0]
    return {"ok": True, "entries": tot, "with_examples": with_ex, "source": "Mauritius_Creole_Dictionary.doc"}


TOOLS = {
    "lookup_kreol": lookup_kreol,
    "ground_kreol_context": ground_kreol_context,
    "kreol_stats": kreol_stats,
}
