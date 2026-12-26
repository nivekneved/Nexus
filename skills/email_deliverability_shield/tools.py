"""Skill: email_deliverability_shield — Pre-send Bounce & Sender Reputation Shield."""
from __future__ import annotations

from contextlib import closing
from pathlib import Path
import sqlite3
from typing import Any

from nexus.core.email_guard import (
    MAU_DB,
    check_mx_cached,
    ensure_suppression_schema,
    get_email_health_stats,
    is_valid_email_syntax,
    sanitize_mau_db_emails,
    suppress_email_or_domain,
    validate_outbound_email,
)


def email_health_report(db_path: Path | None = None) -> dict[str, Any]:
    """Return live email syntax, MX verification, synthetic quarantine, and suppression counts."""
    return get_email_health_stats(db_path=db_path)


def validate_recipient_email(email: str, check_mx: bool = True) -> dict[str, Any]:
    """Validate a single recipient email (syntax, synthetic/disposable, suppression, and live DNS MX)."""
    return validate_outbound_email(email, check_mx=check_mx)


def batch_verify_unverified_mx(limit: int = 100, db_path: Path | None = None) -> dict[str, Any]:
    """Live DNS MX verification on unverified mau.db contacts; marks valid MX=1 and suppresses dead/no-MX domains."""
    p = db_path or MAU_DB
    if not p.exists():
        return {"ok": False, "error": "mau.db not found"}
    ensure_suppression_schema(p)
    lim = max(1, min(int(limit or 100), 500))
    verified_ok = 0
    dead_suppressed = 0
    dead_domains: list[str] = []

    dead_to_suppress: list[tuple[str, str]] = []
    with closing(sqlite3.connect(str(p), timeout=15.0)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """SELECT id, emails
               FROM entities
               WHERE COALESCE(emails, '') != ''
                 AND COALESCE(mx_valid, 0) = 0
                 AND COALESCE(remediation_status, '') NOT IN ('synthetic_quarantined', 'dead_email_suppressed')
               ORDER BY id ASC
               LIMIT ?""",
            (lim,),
        ).fetchall()

        for r in rows:
            first_em = str(r["emails"]).split(",")[0].strip().lower()
            if not is_valid_email_syntax(first_em):
                conn.execute(
                    "UPDATE entities SET mx_valid = 0, remediation_status = 'dead_email_suppressed' WHERE id = ?",
                    (r["id"],),
                )
                dead_suppressed += 1
                continue
            dom = first_em.split("@", 1)[-1]
            mx_ok, _, mx_note = check_mx_cached(dom)
            if mx_ok:
                conn.execute("UPDATE entities SET mx_valid = 1 WHERE id = ?", (r["id"],))
                verified_ok += 1
            elif any(tag in mx_note for tag in ("NXDOMAIN", "NoAnswer", "Empty MX")):
                conn.execute(
                    "UPDATE entities SET emails = '', mx_valid = 0, remediation_status = 'dead_email_suppressed' WHERE id = ?",
                    (r["id"],),
                )
                dead_to_suppress.append((dom, mx_note))
                dead_suppressed += 1
                if dom not in dead_domains:
                    dead_domains.append(dom)
        conn.commit()

    for dom, mx_note in dead_to_suppress:
        suppress_email_or_domain(dom, kind="no_mx", reason=mx_note, source="batch_verify_unverified_mx", db_path=p)

    return {
        "ok": True,
        "checked": len(rows),
        "mx_verified_now": verified_ok,
        "dead_suppressed_now": dead_suppressed,
        "dead_domains_sample": dead_domains[:20],
        "health_after": get_email_health_stats(p),
    }


def sanitize_dead_emails(db_path: Path | None = None) -> dict[str, Any]:
    """Clean malformed email syntax, quarantine synthetic rows, and import bounced targets."""
    return sanitize_mau_db_emails(db_path=db_path)


def list_suppressed_emails(limit: int = 50, db_path: Path | None = None) -> dict[str, Any]:
    """List dead/bounced emails and domains currently blocked by email_suppression."""
    p = db_path or MAU_DB
    if not p.exists():
        return {"ok": False, "error": "mau.db not found"}
    ensure_suppression_schema(p)
    lim = max(1, min(int(limit or 50), 200))
    with closing(sqlite3.connect(str(p), timeout=15.0)) as conn:
        conn.row_factory = sqlite3.Row
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT id, target, kind, reason, source, created_at FROM email_suppression ORDER BY id DESC LIMIT ?",
                (lim,),
            ).fetchall()
        ]
    return {"ok": True, "count": len(rows), "suppressed": rows}


TOOLS = {
    "email_health_report": email_health_report,
    "validate_recipient_email": validate_recipient_email,
    "batch_verify_unverified_mx": batch_verify_unverified_mx,
    "sanitize_dead_emails": sanitize_dead_emails,
    "list_suppressed_emails": list_suppressed_emails,
}
