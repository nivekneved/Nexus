"""Assimilate Mauritius_Creole_Dictionary.doc into SQLite FTS5 (`local_ai/mau.db` -> `kreol_dict` & `kreol_dict_fts`)."""

from __future__ import annotations

import re
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DOC_PATH = ROOT_DIR / "local_ai" / "data" / "Mauritius_Creole_Dictionary.doc"
MAU_DB = ROOT_DIR / "local_ai" / "mau.db"

# Match: headword [optional etymology] : definition. optional examples
ENTRY_RE = re.compile(
    r"^([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9 '\-\(\)]{0,60}?)\s*(?:\[([^\]]{1,120})\])?\s*:\s*(.+)$"
)


def extract_paragraphs(doc_path: Path = DOC_PATH) -> list[str]:
    """Extract clean CP1252 paragraphs from the binary Word 97-2003 .doc file."""
    raw = doc_path.read_bytes()
    # Find the main body starting at the first dictionary entry ('abandon')
    start = raw.find(b"abandon")
    if start < 0:
        start = 0
    # Word 97-2003 body ends before the OLE table/FIB trailing binary blocks (marked by long runs of 0x00 or 0xFF)
    slice_bytes = raw[start:]
    text = slice_bytes.decode("cp1252", errors="ignore")
    # Split by Word paragraph marker \r
    paras: list[str] = []
    for p in text.split("\r"):
        clean = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]+", " ", p)
        clean = re.sub(r"\s+", " ", clean).strip()
        if len(clean) >= 8 and ":" in clean and not clean.startswith("ÿ"):
            paras.append(clean)
    return paras


def parse_entries(doc_path: Path = DOC_PATH) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    seen: set[str] = set()
    for para in extract_paragraphs(doc_path):
        m = ENTRY_RE.match(para)
        if not m:
            continue
        headword = m.group(1).strip()
        etym = (m.group(2) or "").strip()
        rest = m.group(3).strip()
        if len(headword) > 55 or any(ch in headword for ch in ("=", ";", ".")):
            continue
        # Split meaning from example sentences (first sentence before Kreol example with '=')
        if "." in rest:
            meaning, examples = rest.split(".", 1)
            meaning = meaning.strip()
            examples = examples.strip()
        else:
            meaning, examples = rest, ""
        key = headword.lower()
        if key in seen or not meaning:
            continue
        seen.add(key)
        entries.append({
            "headword": headword,
            "etymology": etym,
            "meaning_en": meaning,
            "examples": examples,
            "raw_entry": para[:1200],
        })
    return entries


def assimilate_into_mau_db(doc_path: Path = DOC_PATH, db_path: Path = MAU_DB) -> dict[str, Any]:
    entries = parse_entries(doc_path)
    with closing(sqlite3.connect(str(db_path))) as conn:
        conn.executescript(
            """
            DROP TABLE IF EXISTS kreol_dict_fts;
            DROP TABLE IF EXISTS kreol_dict;
            CREATE TABLE kreol_dict (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                headword TEXT NOT NULL UNIQUE,
                etymology TEXT NOT NULL DEFAULT '',
                meaning_en TEXT NOT NULL,
                examples TEXT NOT NULL DEFAULT '',
                raw_entry TEXT NOT NULL DEFAULT ''
            );
            CREATE INDEX idx_kreol_headword ON kreol_dict(lower(headword));
            CREATE VIRTUAL TABLE kreol_dict_fts USING fts5(
                headword, meaning_en, examples, content='kreol_dict', content_rowid='id'
            );
            """
        )
        conn.executemany(
            "INSERT OR IGNORE INTO kreol_dict(headword, etymology, meaning_en, examples, raw_entry) VALUES (?,?,?,?,?);",
            [(e["headword"], e["etymology"], e["meaning_en"], e["examples"], e["raw_entry"]) for e in entries],
        )
        conn.execute(
            "INSERT INTO kreol_dict_fts(rowid, headword, meaning_en, examples) SELECT id, headword, meaning_en, examples FROM kreol_dict;"
        )
        total = conn.execute("SELECT count(*) FROM kreol_dict;").fetchone()[0]
        conn.commit()
    return {"ok": True, "assimilated_entries": total, "sample": entries[:5]}


if __name__ == "__main__":
    res = assimilate_into_mau_db()
    print(f"ASSIMILATED: {res['assimilated_entries']:,} Mauritian Kreol dictionary entries into local_ai/mau.db!")
    for s in res["sample"]:
        print(f"  - {s['headword']} [{s['etymology']}]: {s['meaning_en']} | ex: {s['examples'][:80]}")
