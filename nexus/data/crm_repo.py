"""Repository for CRM entities, products catalog, transactions, and client-detail queries."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from nexus.core.db_path import get_mau_db_path
from nexus.data.db import fetch_all, fetch_one, get_connection

MAU_DB = get_mau_db_path()

_FREEMAIL_DOMAINS = frozenset({
    "gmail.com", "yahoo.com", "yahoo.fr", "yahoo.co.uk", "yahoo.ca", "yahoo.com.au",
    "hotmail.com", "hotmail.fr", "hotmail.co.uk", "hotmail.it", "hotmail.de",
    "outlook.com", "outlook.fr", "live.com", "live.fr", "live.co.uk",
    "icloud.com", "me.com", "mac.com", "aol.com", "msn.com", "intnet.mu", "orange.mu",
    "myt.mu", "wanadoo.fr", "laposte.net", "gmx.com", "gmx.fr", "mail.com", "yandex.ru",
    "protonmail.com", "proton.me", "googlemail.com", "ymail.com", "rocketmail.com",
    "orange.fr", "free.fr", "sfr.fr", "bbox.fr", "qq.com", "163.com", "126.com",
})
_GENERIC_STEMS = frozenset({
    "mail", "info", "news", "tech", "corp", "home", "shop", "club", "group", "mauritius",
    "telecom", "hotel", "hotels", "travel", "tours", "store", "media", "studio", "agency",
    "digital", "global", "world", "services", "service", "consulting", "finance", "capital",
    "office", "admin", "contact", "business", "enterprise", "solutions", "network", "cloud",
    "data", "soft", "online", "web", "site", "portal", "local",
})


def _extract_corp_domains_and_stems(raw: str) -> tuple[list[str], list[str]]:
    doms: list[str] = []
    stems: list[str] = []
    for part in re.split(r"[,;\s|\"'\[\]]+", (raw or "").lower()):
        d = re.sub(r"^https?://", "", part).split("/")[0].replace("www.", "").strip()
        if not d or "." not in d or d in _FREEMAIL_DOMAINS:
            continue
        if d not in doms:
            doms.append(d)
        stem = d.split(".", 1)[0]
        if len(stem) >= 5 and stem not in _GENERIC_STEMS and stem not in stems:
            stems.append(stem)
    return doms, stems


def _extract_norm_phones(raw: str) -> list[str]:
    out: list[str] = []
    for part in re.split(r"[,;/|\"'\[\]]+", raw or ""):
        d = re.sub(r"\D+", "", part)
        if len(d) < 7:
            continue
        if d.startswith("230") and len(d) >= 10:
            d = d[3:]
        norm = d[-8:] if len(d) >= 8 else d
        if norm not in out:
            out.append(norm)
    return out


def find_matching_safe_contacts(
    domains: str = "",
    phones: str = "",
    whatsapp: str = "",
    limit: int = 50,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Find working safe_contacts matching a business entity's corporate domain, stem, or phone."""
    target_db = db_path or get_mau_db_path()
    if not target_db.exists() or "safe_contacts" not in get_table_names(db_path=target_db):
        return []
    doms, stems = _extract_corp_domains_and_stems(domains)
    norm_phones = _extract_norm_phones(f"{phones},{whatsapp}")
    results: dict[int, dict[str, Any]] = {}

    def _add(rows: list[dict[str, Any]], reason: str) -> None:
        for r in rows:
            rid = int(r["id"])
            if rid in results:
                continue
            em = (r.get("email") or "").strip()
            dom = (r.get("email_domain") or "").strip().lower()
            if em and em.count("@") != 1:
                continue
            if reason == "domain_stem" and (not dom or dom in _FREEMAIL_DOMAINS):
                continue
            name = f"{(r.get('first_name') or '').strip()} {(r.get('last_name') or '').strip()}".strip()
            results[rid] = {
                "id": rid,
                "name": name,
                "email": em,
                "phone": (r.get("phone") or "").strip(),
                "mx_status": (r.get("mx_status") or "").strip(),
                "source": (r.get("source") or "").strip(),
                "match_reason": reason,
            }

    for d in doms:
        _add(
            fetch_all(
                "SELECT id, first_name, last_name, email, email_domain, phone, mx_status, source "
                "FROM safe_contacts WHERE LOWER(email_domain) = ? LIMIT ?",
                (d, int(limit)),
                db_path=target_db,
            ),
            "exact_domain",
        )
    for st in stems:
        _add(
            fetch_all(
                "SELECT id, first_name, last_name, email, email_domain, phone, mx_status, source "
                "FROM safe_contacts WHERE LOWER(email_domain) LIKE ? LIMIT ?",
                (f"{st}.%", int(limit)),
                db_path=target_db,
            ),
            "domain_stem",
        )
    for p in norm_phones:
        _add(
            fetch_all(
                "SELECT id, first_name, last_name, email, email_domain, phone, mx_status, source "
                "FROM safe_contacts WHERE REPLACE(REPLACE(REPLACE(COALESCE(phone,''),' ',''),'-',''),'+','') LIKE ? LIMIT ?",
                (f"%{p}", int(limit)),
                db_path=target_db,
            ),
            "phone",
        )
    return list(results.values())[: int(limit)]


def prune_safe_contacts_by_ids(ids: list[int], db_path: Path | None = None) -> int:
    """Delete safe_contacts rows after they have been saved into a business datasheet."""
    clean_ids = sorted({int(i) for i in ids if int(i) > 0})
    if not clean_ids:
        return 0
    target_db = db_path or get_mau_db_path()
    if not target_db.exists() or "safe_contacts" not in get_table_names(db_path=target_db):
        return 0
    placeholders = ",".join("?" for _ in clean_ids)
    with get_connection(db_path=target_db, row_factory=False) as conn:
        cur = conn.execute(f"DELETE FROM safe_contacts WHERE id IN ({placeholders})", tuple(clean_ids))
        conn.commit()
        return cur.rowcount


def get_table_names(db_path: Path = MAU_DB) -> set[str]:
    if not db_path.exists():
        return set()
    rows = fetch_all("SELECT name FROM sqlite_master WHERE type='table'", db_path=db_path)
    return {r["name"] for r in rows}


def get_product_by_id(pid: str, db_path: Path = MAU_DB) -> dict[str, Any] | None:
    return fetch_one("SELECT * FROM products_catalog WHERE id = ?", (pid,), db_path=db_path)


def list_products_catalog(db_path: Path = MAU_DB) -> list[dict[str, Any]]:
    return fetch_all("SELECT * FROM products_catalog ORDER BY id", db_path=db_path)


def list_client_sites(db_path: Path = MAU_DB) -> list[dict[str, Any]]:
    return fetch_all("SELECT * FROM client_sites", db_path=db_path)


def list_site_incidents_by_slug(slug: str, limit: int = 15, db_path: Path = MAU_DB) -> list[dict[str, Any]]:
    return fetch_all(
        "SELECT * FROM site_incidents WHERE site_slug = ? ORDER BY id DESC LIMIT ?",
        (slug, int(limit)),
        db_path=db_path,
    )


def search_entities_by_term(term: str, limit: int = 5, db_path: Path = MAU_DB) -> list[dict[str, Any]]:
    like_term = f"%{term}%"
    return fetch_all(
        "SELECT id, legal_name, district, domains, emails, phones, whatsapp, social_links, "
        "enrichment_confidence, corporate_story "
        "FROM entities WHERE lower(coalesce(legal_name,'') || ' ' || coalesce(domains,'') || ' ' || coalesce(emails,'')) LIKE ? LIMIT ?",
        (like_term, int(limit)),
        db_path=db_path,
    )


def list_transactions_ledger(db_path: Path = MAU_DB) -> list[dict[str, Any]]:
    return fetch_all("SELECT * FROM transactions_ledger ORDER BY tx_date DESC, id DESC", db_path=db_path)


def list_payments(limit: int = 200, db_path: Path = MAU_DB) -> list[dict[str, Any]]:
    return fetch_all("SELECT * FROM payments ORDER BY id DESC LIMIT ?", (int(limit),), db_path=db_path)


def list_financial_documents(limit: int = 100, db_path: Path = MAU_DB) -> list[dict[str, Any]]:
    return fetch_all("SELECT * FROM financial_documents ORDER BY id DESC LIMIT ?", (int(limit),), db_path=db_path)


def list_recent_whatsapp_messages(limit: int = 300, db_path: Path = MAU_DB) -> list[dict[str, Any]]:
    return fetch_all(
        "SELECT chat_name, sender_name, direction, iso_time, body FROM whatsapp_messages ORDER BY ts DESC, id DESC LIMIT ?",
        (int(limit),),
        db_path=db_path,
    )


def list_recent_messages(limit: int = 200, db_path: Path = MAU_DB) -> list[dict[str, Any]]:
    return fetch_all(
        "SELECT direction, sender_label, client_email, subject, iso_time, substr(body, 1, 180) as preview "
        "FROM messages ORDER BY ts DESC, id DESC LIMIT ?",
        (int(limit),),
        db_path=db_path,
    )


def list_qualified_b2b_targets(tier: str = "platinum", db_path: Path | None = None) -> list[dict[str, Any]]:
    """Return scored DPA-safe Mauritius B2B targets from entities (platinum, gold, or all)."""
    target_db = db_path or get_mau_db_path()
    mode = (tier or "platinum").strip().lower()
    if mode == "platinum":
        extra = "AND COALESCE(TRIM(brn),'') != ''"
    elif mode == "gold":
        extra = "AND COALESCE(TRIM(brn),'') = ''"
    else:
        extra = ""
    rows = fetch_all(
        f"""
        SELECT id, legal_name, brn, vat_no, district, phones, emails, whatsapp,
               domains, social_links, enrichment_source
        FROM entities
        WHERE COALESCE(TRIM(emails),'') != ''
          AND COALESCE(TRIM(phones),'') != ''
          AND COALESCE(TRIM(domains),'') != ''
          {extra}
        ORDER BY legal_name COLLATE NOCASE ASC
        """,
        db_path=target_db,
    )
    out: list[dict[str, Any]] = []
    for r in rows:
        score = 65
        if (r.get("brn") or "").strip():
            score += 15
        if (r.get("vat_no") or "").strip():
            score += 10
        if (r.get("whatsapp") or "").strip():
            score += 5
        if (r.get("social_links") or "").strip():
            score += 5
        row_tier = "PLATINUM" if (r.get("brn") or "").strip() else "GOLD"
        out.append({"tier": row_tier, "score": score, **r})
    out.sort(key=lambda x: (-x["score"], (x.get("legal_name") or "").lower()))
    return out
