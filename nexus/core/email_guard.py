"""Email Bounce & Deliverability Shield — syntax, synthetic/disposable, suppression & DNS MX gate."""
from __future__ import annotations

from contextlib import closing
from pathlib import Path
import re
import sqlite3
import subprocess
import threading
import time
from typing import Any

from nexus.core.db_path import ROOT_DIR, get_mau_db_path

MAU_DB = get_mau_db_path()
CONV_DB = ROOT_DIR / "local_ai" / "conversations.db"

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
SYNTHETIC_DOMAIN_RE = re.compile(r"^client\d+\.mu$")

BLOCKED_DOMAINS = {
    "example.com",
    "example.org",
    "example.net",
    "test.com",
    "invalid",
    "localhost",
    "lemorne-villas.mu",
    "mailinator.com",
    "guerrillamail.com",
    "yopmail.com",
    "10minutemail.com",
    "tempmail.com",
    "trashmail.com",
}
BLOCKED_TLDS = (".xyz", ".top", ".invalid", ".local", ".test")

_MX_CACHE_LOCK = threading.Lock()
_MX_CACHE: dict[str, tuple[float, bool, list[str], str]] = {}
_MX_TTL_SEC = 900.0


def ensure_suppression_schema(db_path: Path | None = None) -> None:
    """Create email_suppression table in mau.db if missing."""
    p = db_path or MAU_DB
    if not p.exists():
        return
    with closing(sqlite3.connect(str(p), timeout=15.0)) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS email_suppression (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target TEXT UNIQUE NOT NULL,
                kind TEXT NOT NULL DEFAULT 'bounce',
                reason TEXT DEFAULT '',
                source TEXT DEFAULT '',
                created_at TEXT DEFAULT ''
            )"""
        )
        conn.commit()


def is_valid_email_syntax(email: str) -> bool:
    """Strict syntax check rejecting URL-encoded junk, spaces, or malformed addresses."""
    em = (email or "").strip()
    if not em or len(em) > 254 or "%20" in em or " " in em or ".." in em:
        return False
    return bool(EMAIL_RE.match(em))


def check_mx_cached(domain: str) -> tuple[bool, list[str], str]:
    """Thread-safe TTL-cached DNS MX lookup."""
    dom = (domain or "").strip().lower()
    if not dom:
        return False, [], "Empty domain"
    now = time.monotonic()
    with _MX_CACHE_LOCK:
        cached = _MX_CACHE.get(dom)
        if cached and (now - cached[0]) < _MX_TTL_SEC:
            return cached[1], cached[2], cached[3]

    mx_hosts: list[str] = []
    ok = False
    note = "No MX records"
    definitive_dead = False
    try:
        import dns.resolver  # type: ignore
        answers = dns.resolver.resolve(dom, "MX", lifetime=4.0)
        mx_hosts = sorted(str(r.exchange).rstrip(".") for r in answers)
        ok = len(mx_hosts) > 0
        definitive_dead = not ok
        note = f"MX OK ({mx_hosts[0]})" if ok else "Empty MX response"
    except ImportError:
        try:
            proc = subprocess.run(
                ["nslookup", "-type=mx", dom],
                capture_output=True,
                text=True,
                timeout=5,
            )
            out = proc.stdout or ""
            mx_hosts = re.findall(r"mail exchanger\s*=\s*([^\s\r\n]+)", out, flags=re.I)
            ok = len(mx_hosts) > 0
            definitive_dead = ("non-existent domain" in out.lower() or "nxdomain" in out.lower())
            note = f"MX OK ({mx_hosts[0]})" if ok else ("NXDOMAIN" if definitive_dead else "DNS offline/inconclusive")
        except Exception as exc:
            note = f"DNS lookup error: {exc}"
    except Exception as exc:
        ename = exc.__class__.__name__
        definitive_dead = ename in ("NXDOMAIN", "NoAnswer")
        note = f"DNS MX failed: {ename}"

    # Only cache definitive results (live MX or NXDOMAIN/NoAnswer); never cache offline NoNameservers
    if ok or definitive_dead:
        with _MX_CACHE_LOCK:
            _MX_CACHE[dom] = (now, ok, mx_hosts, note)
    return ok, mx_hosts, note


def suppress_email_or_domain(
    target: str,
    kind: str = "bounce",
    reason: str = "",
    source: str = "email_guard",
    db_path: Path | None = None,
) -> None:
    """Persistently suppress a dead email or domain in mau.db."""
    t = (target or "").strip().lower()
    if not t:
        return
    p = db_path or MAU_DB
    ensure_suppression_schema(p)
    if not p.exists():
        return
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")
    with closing(sqlite3.connect(str(p), timeout=15.0)) as conn:
        conn.execute(
            """INSERT OR IGNORE INTO email_suppression (target, kind, reason, source, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (t, kind, reason[:300], source, now_str),
        )
        if "@" in t:
            conn.execute(
                "UPDATE entities SET mx_valid = 0, remediation_status = 'dead_email_suppressed' WHERE LOWER(emails) LIKE ?",
                (f"%{t}%",),
            )
        else:
            conn.execute(
                "UPDATE entities SET mx_valid = 0, remediation_status = 'dead_email_suppressed' WHERE LOWER(domains) LIKE ?",
                (f"%{t}%",),
            )
        conn.commit()


def is_suppressed(email: str, db_path: Path | None = None) -> tuple[bool, str]:
    """Check if exact email or its domain is on the suppression list."""
    p = db_path or MAU_DB
    if not p.exists():
        return False, ""
    ensure_suppression_schema(p)
    em = (email or "").strip().lower()
    dom = em.split("@", 1)[-1] if "@" in em else em
    with closing(sqlite3.connect(str(p), timeout=15.0)) as conn:
        row = conn.execute(
            "SELECT target, kind, reason FROM email_suppression WHERE target IN (?, ?) LIMIT 1",
            (em, dom),
        ).fetchone()
    if row:
        return True, f"Suppressed ({row[1]}): {row[2] or row[0]}"
    return False, ""


def validate_outbound_email(
    to_email: str,
    check_mx: bool = True,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Pre-send Bounce & Deliverability Gate for every outbound email."""
    em = (to_email or "").strip().lower()
    if not is_valid_email_syntax(em):
        return {"ok": False, "blocked_bounce": True, "domain": "", "mx_records": [], "reason": f"Invalid email syntax: '{to_email}'"}

    dom = em.split("@", 1)[-1]
    if dom in BLOCKED_DOMAINS or SYNTHETIC_DOMAIN_RE.match(dom) or dom.endswith(BLOCKED_TLDS) or "invalid_domain" in dom:
        return {"ok": False, "blocked_bounce": True, "domain": dom, "mx_records": [], "reason": f"Blocked synthetic/disposable/blacklisted domain: {dom}"}

    sup, sup_reason = is_suppressed(em, db_path=db_path)
    if sup:
        return {"ok": False, "blocked_bounce": True, "domain": dom, "mx_records": [], "reason": sup_reason}

    if check_mx:
        mx_ok, mx_hosts, mx_note = check_mx_cached(dom)
        if not mx_ok and any(tag in mx_note for tag in ("NXDOMAIN", "NoAnswer", "Empty MX")):
            return {"ok": False, "blocked_bounce": True, "domain": dom, "mx_records": [], "reason": f"No deliverable MX for {dom}: {mx_note}"}
        return {"ok": True, "blocked_bounce": False, "domain": dom, "mx_records": mx_hosts, "reason": mx_note}

    return {"ok": True, "blocked_bounce": False, "domain": dom, "mx_records": [], "reason": "Syntax & suppression OK"}


def get_email_health_stats(db_path: Path | None = None) -> dict[str, Any]:
    """Return live email hygiene metrics from mau.db."""
    p = db_path or MAU_DB
    if not p.exists():
        return {"ok": False, "error": "mau.db not found"}
    ensure_suppression_schema(p)
    with closing(sqlite3.connect(str(p), timeout=15.0)) as conn:
        total = conn.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
        with_email = conn.execute("SELECT COUNT(*) FROM entities WHERE COALESCE(emails, '') != ''").fetchone()[0]
        mx_verified = conn.execute("SELECT COUNT(*) FROM entities WHERE COALESCE(emails, '') != '' AND COALESCE(mx_valid, 0) = 1").fetchone()[0]
        synthetic = conn.execute("SELECT COUNT(*) FROM entities WHERE legal_name LIKE 'Enterprise Client #%' OR domains LIKE 'client%.mu%' OR emails LIKE '%@client%.mu%'").fetchone()[0]
        suppressed = conn.execute("SELECT COUNT(*) FROM email_suppression").fetchone()[0]
        bad_syntax = 0
        for (em,) in conn.execute("SELECT emails FROM entities WHERE COALESCE(emails, '') != ''").fetchall():
            parts = [x.strip() for x in em.split(",") if x.strip()]
            if any(not is_valid_email_syntax(x) for x in parts):
                bad_syntax += 1
    return {
        "ok": True,
        "total_entities": total,
        "with_email": with_email,
        "mx_verified": mx_verified,
        "mx_unverified": max(0, with_email - mx_verified),
        "synthetic_records": synthetic,
        "bad_syntax_records": bad_syntax,
        "suppressed_targets": suppressed,
    }


def sanitize_mau_db_emails(
    db_path: Path | None = None,
    conv_db_path: Path | None = None,
) -> dict[str, Any]:
    """Clean malformed emails, quarantine synthetic placeholder rows, and import bounced targets."""
    p = db_path or MAU_DB
    cp = conv_db_path or CONV_DB
    if not p.exists():
        return {"ok": False, "error": "mau.db not found"}
    ensure_suppression_schema(p)
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")
    fixed_syntax = 0
    quarantined_synthetic = 0
    imported_bounces = 0

    with closing(sqlite3.connect(str(p), timeout=15.0)) as conn:
        conn.row_factory = sqlite3.Row
        # 1. Clean malformed emails (e.g. %20ltd%20mauritius%20med360.mu%20karan.juglall@med360.mu)
        rows = conn.execute("SELECT id, emails FROM entities WHERE COALESCE(emails, '') != ''").fetchall()
        for r in rows:
            parts = [x.strip() for x in str(r["emails"]).split(",") if x.strip()]
            cleaned: list[str] = []
            changed = False
            for part in parts:
                if is_valid_email_syntax(part):
                    cleaned.append(part.lower())
                    continue
                changed = True
                # Try salvaging clean email after %20 / whitespace
                sub_tokens = re.split(r"(?:%20|\s)+", part)
                for tok in sub_tokens:
                    tok = tok.strip("<>\"'.,;")
                    if is_valid_email_syntax(tok):
                        cleaned.append(tok.lower())
            if changed:
                deduped = ", ".join(dict.fromkeys(cleaned))
                conn.execute("UPDATE entities SET emails = ? WHERE id = ?", (deduped, r["id"]))
                fixed_syntax += 1

        # 2. Quarantine synthetic Enterprise Client # / client*.mu rows so they are never emailed
        cur = conn.execute(
            """UPDATE entities
               SET emails = '', mx_valid = 0, remediation_status = 'synthetic_quarantined'
               WHERE (legal_name LIKE 'Enterprise Client #%' OR domains LIKE 'client%.mu%' OR emails LIKE '%@client%.mu%')
                 AND (COALESCE(emails, '') != '' OR COALESCE(remediation_status, '') != 'synthetic_quarantined')"""
        )
        quarantined_synthetic = cur.rowcount or 0

        # 3. Sync failed/bounced deliveries from conversations.db into email_suppression
        if cp.exists():
            with closing(sqlite3.connect(str(cp), timeout=15.0)) as cconn:
                has_tbl = cconn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='messages'").fetchone()
                if has_tbl:
                    bounced = cconn.execute(
                        """SELECT DISTINCT client_email, delivery_error
                           FROM messages
                           WHERE direction = 'outbound'
                             AND delivery_status IN ('failed', 'bounced')
                             AND COALESCE(client_email, '') LIKE '%@%'"""
                    ).fetchall()
                    for em, err in bounced:
                        em_clean = str(em).strip().lower()
                        if is_valid_email_syntax(em_clean):
                            conn.execute(
                                """INSERT OR IGNORE INTO email_suppression (target, kind, reason, source, created_at)
                                   VALUES (?, 'bounce', ?, 'conversations_sync', ?)""",
                                (em_clean, str(err or "Previous SMTP failure")[:300], now_str),
                            )
                            imported_bounces += 1
        conn.commit()

    return {
        "ok": True,
        "fixed_syntax_rows": fixed_syntax,
        "quarantined_synthetic_rows": quarantined_synthetic,
        "imported_bounces": imported_bounces,
        "health_after": get_email_health_stats(p),
    }
