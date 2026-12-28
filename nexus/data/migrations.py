"""
Versioned SQLite Migrations & Soft-Delete Trash Helpers
-------------------------------------------------------
- `run_db_migrations(db_path)` applies numbered, idempotent SQL migrations
  inside transactions, recording each applied version in `schema_migrations`.
  Automatically creates a timestamped `.pre_mig.bak` before applying any new
  migration to an existing DB.
- `soft_delete_record()` / `restore_deleted_record()` archive deleted rows
  as JSON in `deleted_records_trash` so accidental deletes are reversible.
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any

from nexus.core.db_path import get_mau_db_path

# Allowlisted tables permitted for generic soft-delete / restore (prevents SQL injection).
_TRASH_ALLOWED_TABLES = frozenset({
    "entities",
    "products_catalog",
    "transactions_ledger",
    "financial_documents",
    "music_releases",
    "sla_contracts",
    "job_applications",
})

MIGRATIONS: list[tuple[int, str, str]] = [
    (
        1,
        "create_schema_migrations_and_trash",
        """
        CREATE TABLE IF NOT EXISTS deleted_records_trash (
            trash_id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_table TEXT NOT NULL,
            source_pk TEXT NOT NULL,
            row_json TEXT NOT NULL,
            actor TEXT NOT NULL DEFAULT 'system',
            reason TEXT NOT NULL DEFAULT '',
            deleted_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_trash_table_pk
            ON deleted_records_trash(source_table, source_pk);
        """,
    ),
    (
        2,
        "add_core_lookup_indexes",
        """
        CREATE INDEX IF NOT EXISTS idx_trash_deleted_at
            ON deleted_records_trash(deleted_at DESC);
        """,
    ),
]


def _backup_before_migration(db_path: Path) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    bak_path = db_path.parent / f"{db_path.stem}_{stamp}.pre_mig.bak"
    with closing(sqlite3.connect(str(db_path), timeout=15.0)) as src, closing(
        sqlite3.connect(str(bak_path))
    ) as dst:
        src.backup(dst)
    return bak_path


def run_db_migrations(db_path: str | Path | None = None, create_backup: bool = True) -> dict[str, Any]:
    """Apply pending numbered SQL migrations to `db_path` (idempotent)."""
    target = Path(db_path) if db_path else get_mau_db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(str(target), timeout=30.0)) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                applied_at TEXT NOT NULL
            )
            """
        )
        applied_versions = {
            int(r[0]) for r in conn.execute("SELECT version FROM schema_migrations").fetchall()
        }
    pending = [m for m in MIGRATIONS if m[0] not in applied_versions]
    backup_file = ""
    if pending and create_backup and target.is_file() and target.stat().st_size > 0:
        backup_file = str(_backup_before_migration(target))

    applied_now: list[int] = []
    now_iso = datetime.now(timezone.utc).isoformat()
    with closing(sqlite3.connect(str(target), timeout=30.0)) as conn:
        for version, name, sql in pending:
            conn.executescript(sql)
            conn.execute(
                "INSERT INTO schema_migrations (version, name, applied_at) VALUES (?, ?, ?)",
                (version, name, now_iso),
            )
            conn.commit()
            applied_now.append(version)

    return {
        "ok": True,
        "db_path": str(target),
        "applied_now": applied_now,
        "current_version": max((m[0] for m in MIGRATIONS), default=0),
        "backup_file": backup_file,
    }


def soft_delete_record(
    table: str,
    pk_col: str,
    pk_val: Any,
    actor: str = "system",
    reason: str = "",
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Archive a row as JSON in `deleted_records_trash` and delete it atomically."""
    if table not in _TRASH_ALLOWED_TABLES:
        return {"ok": False, "error": f"Table '{table}' not allowlisted for soft-delete"}
    if not pk_col.isidentifier():
        return {"ok": False, "error": f"Invalid pk column '{pk_col}'"}
    run_db_migrations(db_path=db_path, create_backup=False)
    target = Path(db_path) if db_path else get_mau_db_path()
    with closing(sqlite3.connect(str(target), timeout=30.0)) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(f'SELECT * FROM "{table}" WHERE "{pk_col}" = ?', (pk_val,)).fetchone()
        if row is None:
            return {"ok": False, "error": "Record not found"}
        now_iso = datetime.now(timezone.utc).isoformat()
        cur = conn.execute(
            """
            INSERT INTO deleted_records_trash (source_table, source_pk, row_json, actor, reason, deleted_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (table, str(pk_val), json.dumps(dict(row), default=str), actor, reason, now_iso),
        )
        conn.execute(f'DELETE FROM "{table}" WHERE "{pk_col}" = ?', (pk_val,))
        conn.commit()
        return {"ok": True, "trash_id": int(cur.lastrowid), "table": table, "pk": str(pk_val)}


def restore_deleted_record(trash_id: int, db_path: str | Path | None = None) -> dict[str, Any]:
    """Restore an archived row from `deleted_records_trash` back into its source table."""
    target = Path(db_path) if db_path else get_mau_db_path()
    with closing(sqlite3.connect(str(target), timeout=30.0)) as conn:
        conn.row_factory = sqlite3.Row
        entry = conn.execute(
            "SELECT * FROM deleted_records_trash WHERE trash_id = ?",
            (int(trash_id),),
        ).fetchone()
        if entry is None:
            return {"ok": False, "error": f"Trash entry {trash_id} not found"}
        table = str(entry["source_table"])
        if table not in _TRASH_ALLOWED_TABLES:
            return {"ok": False, "error": f"Table '{table}' not allowlisted for restore"}
        data = json.loads(entry["row_json"])
        cols = [c for c in data.keys() if c.isidentifier()]
        if not cols:
            return {"ok": False, "error": "Archived row has no valid columns"}
        col_sql = ", ".join(f'"{c}"' for c in cols)
        ph_sql = ", ".join("?" for _ in cols)
        conn.execute(
            f'INSERT OR REPLACE INTO "{table}" ({col_sql}) VALUES ({ph_sql})',
            tuple(data[c] for c in cols),
        )
        conn.execute("DELETE FROM deleted_records_trash WHERE trash_id = ?", (int(trash_id),))
        conn.commit()
        return {"ok": True, "restored_table": table, "source_pk": str(entry["source_pk"])}
