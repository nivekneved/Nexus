"""Repository for Copilot search, entity OSINT updates, sites proof-of-work, and job pipeline."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from nexus.core.db_path import get_mau_db_path
from nexus.data.db import execute_write, fetch_all, fetch_one


def search_products_catalog(query: str, db_path: Path | None = None) -> list[dict[str, Any]]:
    """Search products_catalog by name or English pitch."""
    target = db_path or get_mau_db_path()
    if not target.exists():
        return []
    like = f"%{query}%"
    return fetch_all(
        "SELECT id, name, client, pitch_en FROM products_catalog WHERE LOWER(name) LIKE ? OR LOWER(pitch_en) LIKE ? LIMIT 10",
        (like, like),
        db_path=target,
    )


def count_entities(db_path: Path | None = None) -> int:
    """Return total row count in entities table."""
    target = db_path or get_mau_db_path()
    if not target.exists():
        return 0
    row = fetch_one("SELECT count(*) AS cnt FROM entities;", db_path=target)
    return int(row["cnt"]) if row else 0


def get_client_site_proof(client_query: str, db_path: Path | None = None) -> dict[str, Any]:
    """Return status, latency, and incident count for a matching client_sites row."""
    target = db_path or get_mau_db_path()
    if not target.exists():
        return {"status": "unknown", "avg_latency": "N/A", "incidents": 0}
    like = f"%{client_query.lower()}%"
    row = fetch_one(
        "SELECT id, last_latency_ms, status FROM client_sites WHERE LOWER(name) LIKE ? OR LOWER(id) LIKE ? LIMIT 1",
        (like, like),
        db_path=target,
    )
    if not row:
        return {"status": "unknown", "avg_latency": "N/A", "incidents": 0}
    inc = fetch_one("SELECT COUNT(*) AS cnt FROM site_incidents WHERE site_id = ?", (row["id"],), db_path=target)
    avg_lat = row["last_latency_ms"]
    return {
        "status": row["status"] or "online",
        "avg_latency": f"{avg_lat}ms" if avg_lat is not None else "N/A",
        "incidents": int(inc["cnt"]) if inc else 0,
    }


def get_entity_contact_fields(entity_id: int, db_path: Path | None = None) -> dict[str, Any] | None:
    """Fetch domains, emails, phones, social_links for one entity."""
    target = db_path or get_mau_db_path()
    if entity_id <= 0 or not target.exists():
        return None
    return fetch_one("SELECT domains, emails, phones, social_links FROM entities WHERE id = ?", (entity_id,), db_path=target)


def update_entity_osint(
    entity_id: int,
    *,
    domains: str,
    emails: str,
    phones: str,
    social_links: str,
    mx_valid: Any,
    enrichment_source: str,
    enrichment_confidence: Any,
    corporate_story: str,
    osint_audit_log: list[Any],
    remediation_status: str,
    db_path: Path | None = None,
) -> None:
    """Persist merged OSINT enrichment fields for an entity."""
    target = db_path or get_mau_db_path()
    execute_write(
        """UPDATE entities SET domains=?, emails=?, phones=?, social_links=?, mx_valid=?,
           osint_enriched_at=datetime('now'), enrichment_source=?, enrichment_confidence=?,
           corporate_story=?, osint_audit_log=?, remediation_status=? WHERE id=?""",
        (
            domains, emails, phones, social_links, mx_valid,
            enrichment_source, enrichment_confidence, corporate_story,
            json.dumps(osint_audit_log), remediation_status, entity_id,
        ),
        db_path=target,
    )


def ensure_job_pipeline_table(db_path: Path | None = None) -> None:
    """Create job_pipeline table if missing."""
    execute_write(
        """CREATE TABLE IF NOT EXISTS job_pipeline (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            target_company TEXT,
            executive_role TEXT,
            salary_band TEXT,
            pipeline_status TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );""",
        db_path=db_path,
    )


def add_job_pipeline(
    target_company: str,
    executive_role: str,
    salary_band: str,
    pipeline_status: str,
    db_path: Path | None = None,
) -> int:
    """Insert a new executive role into job_pipeline."""
    ensure_job_pipeline_table(db_path=db_path)
    return execute_write(
        "INSERT INTO job_pipeline (target_company, executive_role, salary_band, pipeline_status) VALUES (?, ?, ?, ?)",
        (target_company, executive_role, salary_band, pipeline_status),
        db_path=db_path,
    )


def list_job_pipeline(db_path: Path | None = None) -> list[dict[str, Any]]:
    """Return all job_pipeline rows ordered newest first."""
    target = db_path or get_mau_db_path()
    if not target.exists():
        return []
    try:
        return fetch_all("SELECT * FROM job_pipeline ORDER BY id DESC", db_path=target)
    except Exception:
        return []
