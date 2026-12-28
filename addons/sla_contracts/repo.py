"""
SQLite repository for Assignable SLA Contracts & MRR Tracker addon.
"""
from __future__ import annotations

from contextlib import closing
import sqlite3
from typing import Any

from nexus.core.db_path import get_mau_db_path


def ensure_sla_table(conn: sqlite3.Connection) -> None:
    """Create sla_contracts table if it does not already exist."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sla_contracts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_name TEXT NOT NULL,
            platform_name TEXT NOT NULL,
            monthly_fee_mur REAL NOT NULL,
            term_months INTEGER DEFAULT 12,
            assignable INTEGER DEFAULT 1,
            contract_path TEXT DEFAULT '',
            status TEXT DEFAULT 'active',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()


def get_sla_summary_rows() -> tuple[list[dict[str, Any]], float]:
    """Return (sla_contracts rows ordered newest first, products_catalog retainer sum)."""
    db_path = get_mau_db_path()
    if not db_path.exists():
        return [], 0.0
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        conn.row_factory = sqlite3.Row
        ensure_sla_table(conn)
        contracts = [dict(r) for r in conn.execute("SELECT * FROM sla_contracts ORDER BY id DESC").fetchall()]
        has_catalog = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='products_catalog'"
        ).fetchone()
        catalog_mrr = (
            float(conn.execute("SELECT COALESCE(SUM(retainer_mur), 0) FROM products_catalog").fetchone()[0] or 0)
            if has_catalog
            else 0.0
        )
    return contracts, catalog_mrr


def insert_sla_contract(
    client_name: str,
    platform_name: str,
    monthly_fee_mur: float,
    term_months: int,
    contract_path: str,
) -> None:
    """Persist an assignable active SLA contract record."""
    db_path = get_mau_db_path()
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        ensure_sla_table(conn)
        conn.execute(
            "INSERT INTO sla_contracts (client_name, platform_name, monthly_fee_mur, term_months, assignable, contract_path, status) "
            "VALUES (?, ?, ?, ?, 1, ?, 'active')",
            (client_name, platform_name, monthly_fee_mur, term_months, contract_path),
        )
        conn.commit()
