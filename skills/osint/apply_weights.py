"""Apply externalized OSINT confidence weights to mau.db without modifying tools.py.

Usage:
    .venv/Scripts/python.exe skills/osint/apply_weights.py
    .venv/Scripts/python.exe skills/osint/apply_weights.py --weights skills/osint/weights.json --dry-run
    .venv/Scripts/python.exe skills/osint/apply_weights.py --all
"""

from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import sqlite3
import sys
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from skills.osint.tools import MAU_DB, WEIGHTS_FILE, compute_osint_confidence, load_confidence_weights


def _parse_audit_log(raw_log: str | None) -> dict[str, Any]:
    if not raw_log or not raw_log.strip():
        return {}
    try:
        parsed = json.loads(raw_log)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


def _has_socials(raw_socials: str | None, audit_log: dict[str, Any]) -> bool:
    if audit_log.get("socials_found"):
        return True
    if not raw_socials or not raw_socials.strip() or raw_socials.strip() == "{}":
        return False
    try:
        parsed = json.loads(raw_socials)
        return isinstance(parsed, dict) and any(bool(v) for v in parsed.values())
    except Exception:
        return False


def _relevant_hits_from_audit(audit_log: dict[str, Any]) -> int:
    search_logs = audit_log.get("search_logs")
    if isinstance(search_logs, list):
        total = 0
        for entry in search_logs:
            if isinstance(entry, dict):
                total += int(entry.get("count") or 0)
        return total
    return 0


def apply_osint_weights(
    *,
    weights_path: str | Path = "",
    db_path: str | Path = "",
    include_all: bool = False,
    dry_run: bool = False,
    backup: bool = True,
) -> dict[str, Any]:
    """Recalculate enrichment_confidence in mau.db using weights from weights_path."""
    w_path = Path(weights_path) if weights_path else WEIGHTS_FILE
    if not w_path.exists():
        return {"ok": False, "error": f"Weights file not found: {w_path}"}

    target_db = Path(db_path) if db_path else MAU_DB
    if not target_db.exists():
        return {"ok": False, "error": f"Database not found: {target_db}"}

    weights = load_confidence_weights(w_path)
    backup_path = ""
    if not dry_run and backup:
        backup_dir = ROOT_DIR / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        backup_file = backup_dir / f"mau_pre_weights_{stamp}.db"
        shutil.copy2(target_db, backup_file)
        backup_path = str(backup_file)

    where_clause = "" if include_all else "WHERE osint_enriched_at IS NOT NULL OR coalesce(trim(osint_audit_log), '') != ''"
    processed = 0
    updated = 0
    unchanged = 0

    with closing(sqlite3.connect(str(target_db), timeout=30.0)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            f"""
            SELECT id, emails, social_links, mx_valid, enrichment_confidence, osint_audit_log
            FROM entities
            {where_clause}
            """
        ).fetchall()

        for row in rows:
            processed += 1
            audit = _parse_audit_log(row["osint_audit_log"])
            fetched_urls = audit.get("fetched_urls")
            site_ok = isinstance(fetched_urls, list) and len(fetched_urls) > 0
            mx_ok = bool(row["mx_valid"])
            has_soc = _has_socials(row["social_links"], audit)
            has_em = bool((row["emails"] or "").strip()) or int(audit.get("emails_found") or 0) > 0
            rel_hits = _relevant_hits_from_audit(audit)

            new_conf = compute_osint_confidence(
                site_ok=site_ok,
                mx_ok=mx_ok,
                has_socials=has_soc,
                has_emails=has_em,
                relevant_hits=rel_hits,
                weights=weights,
            )
            old_conf = row["enrichment_confidence"]
            if old_conf is not None and abs(float(old_conf) - new_conf) < 1e-6:
                unchanged += 1
                continue

            if not dry_run:
                conn.execute(
                    "UPDATE entities SET enrichment_confidence = ? WHERE id = ?",
                    (new_conf, row["id"]),
                )
            updated += 1

        if not dry_run and updated > 0:
            conn.commit()

    return {
        "ok": True,
        "dry_run": dry_run,
        "include_all": include_all,
        "weights_file": str(w_path),
        "weights_used": weights,
        "db_path": str(target_db),
        "backup_path": backup_path or None,
        "processed": processed,
        "updated": updated,
        "unchanged": unchanged,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply externalized OSINT confidence weights to mau.db.")
    parser.add_argument("--weights", default=str(WEIGHTS_FILE), help="Path to weights JSON file.")
    parser.add_argument("--db", default=str(MAU_DB), help="Path to SQLite database.")
    parser.add_argument("--all", action="store_true", help="Recalculate for all entities, not only OSINT-enriched rows.")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without modifying the database.")
    parser.add_argument("--no-backup", action="store_true", help="Skip pre-write database backup.")
    args = parser.parse_args()

    res = apply_osint_weights(
        weights_path=args.weights,
        db_path=args.db,
        include_all=args.all,
        dry_run=args.dry_run,
        backup=not args.no_backup,
    )
    print(json.dumps(res, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
