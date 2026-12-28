"""Shared HITL guardrail and audit log helpers for travellounge & travellounge_dev skills."""

from __future__ import annotations
import logging

from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any, Callable

from nexus.core.utils import creator_override_enabled


def log_tl_audit(
    db_path: Path,
    tool: str,
    target_id: str,
    payload: dict[str, Any],
    status: str,
    summary: str,
    open_db: Callable[[], sqlite3.Connection] | None = None,
) -> None:
    """Persist an audit entry into tl_audit_log for TravelLounge skills."""
    try:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = open_db() if open_db else sqlite3.connect(str(db_path))
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tl_audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    tool TEXT NOT NULL,
                    target_id TEXT,
                    payload_json TEXT,
                    status TEXT NOT NULL,
                    response_summary TEXT
                )
                """
            )
            conn.execute(
                """
                INSERT INTO tl_audit_log (created_at, actor, tool, target_id, payload_json, status, response_summary)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now(timezone.utc).isoformat(),
                    "aiDeven",
                    tool,
                    target_id,
                    json.dumps(payload, ensure_ascii=False)[:4000],
                    status,
                    str(summary)[:1000],
                ),
            )
            conn.commit()
        finally:
            conn.close()
    except sqlite3.Error as _exc:
        logging.getLogger(__name__).debug("%s", _exc)


def hitl_tl_gate(
    *,
    db_path: Path,
    tool: str,
    target_id: str,
    preview: dict[str, Any],
    confirmed: bool,
    env_path: Path | None = None,
    open_db: Callable[[], sqlite3.Connection] | None = None,
    auth_check: Callable[[], dict[str, Any] | None] | None = None,
) -> dict[str, Any] | None:
    """Enforce HITL confirmation gate or Creator Override for TravelLounge tools."""
    if confirmed or creator_override_enabled(env_path=env_path):
        return auth_check() if auth_check else None
    log_tl_audit(db_path, tool, target_id, preview, "HITL_REQUIRED", "Awaiting creator confirmation", open_db=open_db)
    return {
        "ok": False,
        "status": "CONFIRMATION_REQUIRED",
        "tool": tool,
        "target_id": target_id,
        "preview": preview,
        "message": "HITL guardrail active. Re-call with confirmed=True (or set AIDEVEN_CREATOR_OVERRIDE=true) to execute.",
    }
