"""Repository for prospect & entity queries (data access only)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from nexus.core.db_path import get_mau_db_path
from nexus.data.db import fetch_all


def list_domain_prospects(q: str = "", limit: int = 25, db_path: Path | None = None) -> list[dict[str, Any]]:
    """Return Mauritian entity prospects with domains, excluding synthetic/suppressed rows."""
    target_db = db_path or get_mau_db_path()
    if not target_db.exists():
        return []
    safe_limit = max(1, min(int(limit), 100))
    q_clean = q.strip().lower()
    if q_clean:
        rows = fetch_all(
            """SELECT legal_name, district, phones, domains FROM entities
               WHERE (lower(legal_name) LIKE ? OR lower(domains) LIKE ?)
                 AND legal_name NOT LIKE 'Enterprise Client #%'
                 AND domains NOT LIKE 'client%.mu%'
                 AND COALESCE(remediation_status, '') NOT IN ('synthetic_quarantined', 'dead_email_suppressed')
               LIMIT ?;""",
            (f"%{q_clean}%", f"%{q_clean}%", safe_limit),
            db_path=target_db,
        )
    else:
        rows = fetch_all(
            """SELECT legal_name, district, phones, domains FROM entities
               WHERE domains IS NOT NULL AND length(domains) > 3
                 AND legal_name NOT LIKE 'Enterprise Client #%'
                 AND domains NOT LIKE 'client%.mu%'
                 AND COALESCE(remediation_status, '') NOT IN ('synthetic_quarantined', 'dead_email_suppressed')
               LIMIT ?;""",
            (safe_limit,),
            db_path=target_db,
        )
    for d in rows:
        d["company"] = d.get("legal_name", "")
        d["website"] = d.get("domains", "")
        d["contact_name"] = "Director"
    return rows
