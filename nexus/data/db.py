"""Shared SQLite connection and single-result query helpers for nexus/data."""

from __future__ import annotations
import logging

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Any, Iterator

from nexus.core.db_path import get_mau_db_path


@contextmanager
def get_connection(db_path: Path | None = None, row_factory: bool = True) -> Iterator[sqlite3.Connection]:
    """Yield a properly closed SQLite connection to mau.db (or custom db_path)."""
    target = db_path or get_mau_db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), timeout=30.0)
    if row_factory:
        conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def fetch_all(sql: str, params: tuple[Any, ...] = (), db_path: Path | None = None) -> list[dict[str, Any]]:
    """Execute a SELECT query and return all rows as dicts."""
    with get_connection(db_path=db_path, row_factory=True) as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def fetch_one(sql: str, params: tuple[Any, ...] = (), db_path: Path | None = None) -> dict[str, Any] | None:
    """Execute a SELECT query and return one row as a dict, or None."""
    with get_connection(db_path=db_path, row_factory=True) as conn:
        row = conn.execute(sql, params).fetchone()
    return dict(row) if row is not None else None


def execute_write(sql: str, params: tuple[Any, ...] = (), db_path: Path | None = None) -> int:
    """Execute an INSERT/UPDATE/DELETE statement, commit, and return lastrowid or rowcount."""
    with get_connection(db_path=db_path, row_factory=False) as conn:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid or cur.rowcount


def ensure_mau_wal_and_indexes(db_path: Path | None = None) -> None:
    """Enable WAL mode and core performance indexes on mau.db if it exists."""
    target = db_path or get_mau_db_path()
    if not target.exists():
        return
    try:
        with get_connection(db_path=target, row_factory=False) as conn:
            for stmt in (
                "PRAGMA journal_mode=WAL;",
                "PRAGMA synchronous=NORMAL;",
                "PRAGMA busy_timeout=5000;",
                "PRAGMA temp_store=MEMORY;",
                "PRAGMA cache_size=-16000;",
                "CREATE INDEX IF NOT EXISTS idx_fin_docs_type_id ON financial_documents(doc_type, id DESC);",
                "CREATE INDEX IF NOT EXISTS idx_entities_legal_name ON entities(legal_name);",
                "CREATE INDEX IF NOT EXISTS idx_wa_msg_chat_id ON whatsapp_messages(chat_jid, id DESC);",
                "PRAGMA optimize;",
            ):
                conn.execute(stmt)
    except Exception as _exc:
        logging.getLogger(__name__).debug("%s", _exc)
