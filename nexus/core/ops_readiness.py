"""
Operational Readiness, Backup Integrity & Rotation Helpers
----------------------------------------------------------
Read-only pre-flight checks and safe backup utilities. Never logs or returns
secret values. `rotate_backups()` defaults to `dry_run=True` for safety.
"""
from __future__ import annotations

from contextlib import closing
import os
from pathlib import Path
import shutil
import sqlite3
from typing import Any

from nexus.core.db_path import ROOT_DIR, get_mau_db_path

_CORE_KEY_ENVS = (
    "GEMINI_API_KEY",
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "XAI_API_KEY",
    "DEEPSEEK_API_KEY",
    "MISTRAL_API_KEY",
    "OPENROUTER_API_KEY",
    "OLLAMA_API_KEY",
)


def verify_backup_integrity(backup_path: str | Path) -> dict[str, Any]:
    """Open a SQLite backup read-only and verify PRAGMA integrity_check + core row counts."""
    path = Path(backup_path)
    if not path.is_file():
        return {"ok": False, "path": str(path), "error": "Backup file not found"}
    try:
        with closing(sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True, timeout=10.0)) as conn:
            check = conn.execute("PRAGMA integrity_check;").fetchone()[0]
            tables = {
                r[0]
                for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            }
            counts: dict[str, int] = {}
            for tbl in ("entities", "products_catalog", "transactions_ledger", "financial_documents"):
                if tbl in tables:
                    counts[tbl] = int(conn.execute(f'SELECT COUNT(*) FROM "{tbl}"').fetchone()[0])
        return {
            "ok": check == "ok",
            "path": str(path),
            "size_bytes": path.stat().st_size,
            "integrity": check,
            "table_count": len(tables),
            "core_counts": counts,
        }
    except Exception as exc:
        return {"ok": False, "path": str(path), "error": str(exc)}


def rotate_backups(
    backup_dir: str | Path | None = None,
    keep_latest: int = 12,
    pattern: str = "*.db",
    dry_run: bool = True,
) -> dict[str, Any]:
    """Prune old backup files beyond `keep_latest` (defaults to `dry_run=True`)."""
    target_dir = Path(backup_dir) if backup_dir else (ROOT_DIR / "backups")
    if not target_dir.is_dir():
        return {"ok": True, "dir": str(target_dir), "total": 0, "kept": 0, "candidates": [], "deleted": [], "dry_run": dry_run}
    files = sorted(
        (p for p in target_dir.glob(pattern) if p.is_file()),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    keep_n = max(1, int(keep_latest))
    to_prune = files[keep_n:]
    deleted: list[str] = []
    if not dry_run:
        for p in to_prune:
            p.unlink(missing_ok=True)
            deleted.append(p.name)
    return {
        "ok": True,
        "dir": str(target_dir),
        "dry_run": dry_run,
        "total": len(files),
        "kept": min(len(files), keep_n),
        "candidates": [p.name for p in to_prune],
        "deleted": deleted,
    }


def check_env_readiness() -> dict[str, Any]:
    """Return safe pre-flight environment diagnostics (zero secret values exposed)."""
    mau_db = get_mau_db_path()
    backups_dir = ROOT_DIR / "backups"
    backup_files = list(backups_dir.glob("*.db")) if backups_dir.is_dir() else []
    disk = shutil.disk_usage(str(ROOT_DIR))
    disk_free_gb = round(disk.free / (1024 ** 3), 2)
    onedrive_risk = "onedrive" in str(mau_db).lower()
    local_only = os.getenv("AIDEVEN_SOVEREIGN_LOCAL_ONLY", "").strip().lower() in ("1", "true", "yes")
    env_name = (os.getenv("AIDEVEN_ENV") or "development").strip().lower()
    creator_override = os.getenv("AIDEVEN_CREATOR_OVERRIDE", "false").strip().lower() in ("1", "true", "yes")
    configured_cloud_keys = [k for k in _CORE_KEY_ENVS if (os.getenv(k) or "").strip()]

    warnings: list[str] = []
    if not mau_db.is_file():
        warnings.append("local_ai/mau.db is missing.")
    if onedrive_risk:
        warnings.append("mau.db sits inside a OneDrive-synced folder (SQLite WAL conflict risk).")
    if creator_override:
        warnings.append("AIDEVEN_CREATOR_OVERRIDE is enabled (safety gates bypassed).")
    if disk_free_gb < 5.0:
        warnings.append(f"Low disk free space: {disk_free_gb} GB.")

    return {
        "ok": True,
        "env": env_name,
        "local_only": local_only,
        "active_provider": "ollama" if local_only else (os.getenv("AIDEVEN_ACTIVE_PROVIDER") or "ollama").strip().lower(),
        "creator_override_env": creator_override,
        "mau_db_exists": mau_db.is_file(),
        "mau_db_size_mb": round(mau_db.stat().st_size / (1024 ** 2), 2) if mau_db.is_file() else 0.0,
        "backup_count": len(backup_files),
        "disk_free_gb": disk_free_gb,
        "onedrive_sync_risk": onedrive_risk,
        "configured_cloud_keys": configured_cloud_keys,
        "warnings": warnings,
    }
