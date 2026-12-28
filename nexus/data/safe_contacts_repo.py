"""Repository for CRUD, faceted filtering, sorting, and pagination of safe_contacts."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from nexus.core.db_path import get_mau_db_path
from nexus.data.db import fetch_one, get_connection

_FREEMAIL = frozenset({
    "gmail.com", "yahoo.com", "yahoo.fr", "yahoo.co.uk", "yahoo.ca", "yahoo.com.au",
    "hotmail.com", "hotmail.fr", "hotmail.co.uk", "hotmail.it", "hotmail.de",
    "outlook.com", "outlook.fr", "live.com", "live.fr", "live.co.uk",
    "icloud.com", "me.com", "mac.com", "aol.com", "msn.com", "intnet.mu", "orange.mu",
    "myt.mu", "wanadoo.fr", "laposte.net", "gmx.com", "gmx.fr", "mail.com", "yandex.ru",
    "protonmail.com", "proton.me", "googlemail.com", "ymail.com", "rocketmail.com",
    "orange.fr", "free.fr", "sfr.fr", "bbox.fr", "qq.com", "163.com", "126.com",
})

_SORT_MAP = {
    "id": "id",
    "first_name": "LOWER(COALESCE(first_name,''))",
    "last_name": "LOWER(COALESCE(last_name,''))",
    "email": "LOWER(COALESCE(email,''))",
    "email_domain": "LOWER(COALESCE(email_domain,''))",
    "phone": "COALESCE(phone,'')",
    "contact_group": "LOWER(COALESCE(contact_group,''))",
    "source": "LOWER(COALESCE(source,''))",
    "mx_status": "LOWER(COALESCE(mx_status,''))",
    "birth_date": "COALESCE(birth_date,'')",
}


def _db(db_path: Path | None) -> Path:
    return db_path or get_mau_db_path()


def _table_exists(target: Path) -> bool:
    if not target.exists():
        return False
    row = fetch_one(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='safe_contacts'",
        db_path=target,
    )
    return row is not None


def get_facets(db_path: Path | None = None) -> dict[str, Any]:
    """Return total count and category breakdowns for filter dropdowns/chips."""
    target = _db(db_path)
    if not _table_exists(target):
        return {"total": 0, "with_email": 0, "with_phone": 0, "with_name": 0, "groups": [], "sources": [], "mx_statuses": [], "top_domains": []}
    with get_connection(db_path=target, row_factory=True) as conn:
        tot = conn.execute("SELECT COUNT(*) FROM safe_contacts").fetchone()[0]
        with_em = conn.execute("SELECT COUNT(*) FROM safe_contacts WHERE TRIM(COALESCE(email,'')) != ''").fetchone()[0]
        with_ph = conn.execute("SELECT COUNT(*) FROM safe_contacts WHERE TRIM(COALESCE(phone,'')) != ''").fetchone()[0]
        with_nm = conn.execute(
            "SELECT COUNT(*) FROM safe_contacts WHERE TRIM(COALESCE(first_name,'')) != '' OR TRIM(COALESCE(last_name,'')) != ''"
        ).fetchone()[0]
        groups = [dict(r) for r in conn.execute("SELECT COALESCE(NULLIF(TRIM(contact_group),''),'(none)') AS value, COUNT(*) AS count FROM safe_contacts GROUP BY 1 ORDER BY 2 DESC")]
        sources = [dict(r) for r in conn.execute("SELECT COALESCE(NULLIF(TRIM(source),''),'(none)') AS value, COUNT(*) AS count FROM safe_contacts GROUP BY 1 ORDER BY 2 DESC")]
        mxs = [dict(r) for r in conn.execute("SELECT COALESCE(NULLIF(TRIM(mx_status),''),'(none)') AS value, COUNT(*) AS count FROM safe_contacts GROUP BY 1 ORDER BY 2 DESC")]
        doms = [r[0] for r in conn.execute("SELECT LOWER(TRIM(email_domain)) FROM safe_contacts WHERE TRIM(COALESCE(email_domain,'')) != '' GROUP BY 1 ORDER BY COUNT(*) DESC LIMIT 40")]
    return {
        "total": tot,
        "with_email": with_em,
        "with_phone": with_ph,
        "with_name": with_nm,
        "groups": groups,
        "sources": sources,
        "mx_statuses": mxs,
        "top_domains": doms,
    }


def list_contacts(
    q: str = "",
    contact_group: str = "",
    source: str = "",
    mx_status: str = "",
    domain: str = "",
    has_phone: str = "",
    has_name: str = "",
    has_email: str = "",
    sort_by: str = "id",
    sort_dir: str = "desc",
    limit: int = 100,
    offset: int = 0,
    db_path: Path | None = None,
) -> tuple[int, list[dict[str, Any]]]:
    """Query safe_contacts with filters, search, sorting, and pagination."""
    target = _db(db_path)
    if not _table_exists(target):
        return 0, []

    where: list[str] = []
    params: list[Any] = []
    if q.strip():
        like = f"%{q.strip().lower()}%"
        where.append(
            "(LOWER(COALESCE(first_name,'') || ' ' || COALESCE(last_name,'') || ' ' || "
            "COALESCE(email,'') || ' ' || COALESCE(phone,'') || ' ' || COALESCE(email_domain,'') || ' ' || "
            "COALESCE(source,'')) LIKE ?)"
        )
        params.append(like)
    if contact_group.strip():
        where.append("COALESCE(contact_group,'') = ?")
        params.append(contact_group.strip())
    if source.strip():
        where.append("COALESCE(source,'') = ?")
        params.append(source.strip())
    if mx_status.strip():
        where.append("COALESCE(mx_status,'') = ?")
        params.append(mx_status.strip())
    if domain.strip():
        where.append("LOWER(COALESCE(email_domain,'')) LIKE ?")
        params.append(f"%{domain.strip().lower()}%")
    if has_phone == "1":
        where.append("TRIM(COALESCE(phone,'')) != ''")
    elif has_phone == "0":
        where.append("TRIM(COALESCE(phone,'')) = ''")
    if has_name == "1":
        where.append("(TRIM(COALESCE(first_name,'')) != '' OR TRIM(COALESCE(last_name,'')) != '')")
    elif has_name == "0":
        where.append("(TRIM(COALESCE(first_name,'')) = '' AND TRIM(COALESCE(last_name,'')) = '')")
    if has_email == "1":
        where.append("TRIM(COALESCE(email,'')) != ''")
    elif has_email == "0":
        where.append("TRIM(COALESCE(email,'')) = ''")

    where_sql = f"WHERE {' AND '.join(where)}" if where else ""
    sort_expr = _SORT_MAP.get(sort_by, "id")
    direction = "ASC" if sort_dir.lower() == "asc" else "DESC"
    cap = max(1, min(int(limit), 500))
    off = max(0, int(offset))

    with get_connection(db_path=target, row_factory=True) as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM safe_contacts {where_sql}", tuple(params)).fetchone()[0]
        rows = conn.execute(
            "SELECT id, first_name, last_name, email, alt_emails, email_domain, phone, alt_phones, "
            "gender, birth_date, locale, contact_group, source, mx_status, contact_type, imported_at "
            f"FROM safe_contacts {where_sql} ORDER BY {sort_expr} {direction}, id DESC LIMIT ? OFFSET ?",
            (*params, cap, off),
        ).fetchall()
    return int(total), [dict(r) for r in rows]


def get_contact(contact_id: int, db_path: Path | None = None) -> dict[str, Any] | None:
    target = _db(db_path)
    if not _table_exists(target):
        return None
    return fetch_one("SELECT * FROM safe_contacts WHERE id = ?", (int(contact_id),), db_path=target)


def _derive_domain(email: str | None) -> str | None:
    em = (email or "").strip().lower()
    if "@" in em and "." in em.split("@", 1)[1]:
        return em.split("@", 1)[1]
    return None


def create_contact(data: dict[str, Any], db_path: Path | None = None) -> int:
    target = _db(db_path)
    em_clean = (data.get("email") or "").strip().lower() or None
    dom = _derive_domain(em_clean)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path=target, row_factory=False) as conn:
        cur = conn.execute(
            "INSERT INTO safe_contacts ("
            "first_name, last_name, email, alt_emails, email_domain, phone, alt_phones, "
            "gender, birth_date, locale, contact_group, source, mx_status, contact_type, imported_at"
            ") VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                (data.get("first_name") or "").strip(),
                (data.get("last_name") or "").strip(),
                em_clean,
                (data.get("alt_emails") or "").strip(),
                dom,
                (data.get("phone") or "").strip(),
                (data.get("alt_phones") or "").strip(),
                (data.get("gender") or "").strip(),
                (data.get("birth_date") or "").strip(),
                (data.get("locale") or "").strip(),
                (data.get("contact_group") or "personal_email").strip(),
                (data.get("source") or "manual_ui").strip(),
                (data.get("mx_status") or ("valid" if em_clean else "no_email")).strip(),
                (data.get("contact_type") or "personal").strip(),
                now,
            ),
        )
        conn.commit()
        return int(cur.lastrowid or 0)


def update_contact(contact_id: int, data: dict[str, Any], db_path: Path | None = None) -> int:
    target = _db(db_path)
    em_clean = (data.get("email") or "").strip().lower() or None
    dom = _derive_domain(em_clean)
    with get_connection(db_path=target, row_factory=False) as conn:
        cur = conn.execute(
            "UPDATE safe_contacts SET "
            "first_name=?, last_name=?, email=?, alt_emails=?, email_domain=?, phone=?, alt_phones=?, "
            "gender=?, birth_date=?, locale=?, contact_group=?, source=?, mx_status=?, contact_type=? "
            "WHERE id=?",
            (
                (data.get("first_name") or "").strip(),
                (data.get("last_name") or "").strip(),
                em_clean,
                (data.get("alt_emails") or "").strip(),
                dom,
                (data.get("phone") or "").strip(),
                (data.get("alt_phones") or "").strip(),
                (data.get("gender") or "").strip(),
                (data.get("birth_date") or "").strip(),
                (data.get("locale") or "").strip(),
                (data.get("contact_group") or "personal_email").strip(),
                (data.get("source") or "manual_ui").strip(),
                (data.get("mx_status") or ("valid" if em_clean else "no_email")).strip(),
                (data.get("contact_type") or "personal").strip(),
                int(contact_id),
            ),
        )
        conn.commit()
        return int(cur.rowcount)


def delete_contacts(ids: list[int], db_path: Path | None = None) -> int:
    clean_ids = sorted({int(i) for i in ids if int(i) > 0})
    if not clean_ids:
        return 0
    target = _db(db_path)
    if not _table_exists(target):
        return 0
    ph = ",".join("?" for _ in clean_ids)
    with get_connection(db_path=target, row_factory=False) as conn:
        cur = conn.execute(f"DELETE FROM safe_contacts WHERE id IN ({ph})", tuple(clean_ids))
        conn.commit()
        return int(cur.rowcount)


def _merge_csv_list(existing: str | None, addition: str | None) -> str:
    txt = str(existing or "").strip()
    items: list[str] = []
    if txt.startswith("["):
        try:
            arr = json.loads(txt)
            if isinstance(arr, list):
                items = [str(x).strip() for x in arr if str(x).strip()]
        except Exception:
            items = []
    if not items and txt:
        items = [x.strip() for x in re.split(r"[,;\n]+", txt) if x.strip()]
    seen = {re.sub(r"\s+", "", x.lower()) for x in items}
    for cand in [x.strip() for x in re.split(r"[,;\n]+", str(addition or "")) if x.strip()]:
        key = re.sub(r"\s+", "", cand.lower())
        if key not in seen:
            items.append(cand)
            seen.add(key)
    return ", ".join(items)


def move_contacts_to_b2b(ids: list[int], target_table: str, db_path: Path | None = None) -> dict[str, int]:
    """Atomically move safe_contacts rows to entities or international_entities (merge by corporate domain)."""
    if target_table not in ("entities", "international_entities"):
        raise ValueError("target_table must be 'entities' or 'international_entities'")
    clean_ids = sorted({int(i) for i in ids if int(i) > 0})
    if not clean_ids:
        return {"moved": 0, "inserted": 0, "merged": 0}

    target_db = _db(db_path)
    if not _table_exists(target_db):
        return {"moved": 0, "inserted": 0, "merged": 0}

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    default_district = "Port Louis" if target_table == "entities" else "International"
    ph = ",".join("?" for _ in clean_ids)
    inserted = 0
    merged = 0
    moved_ids: list[int] = []

    with get_connection(db_path=target_db, row_factory=True) as conn:
        rows = conn.execute(
            "SELECT id, first_name, last_name, email, alt_emails, email_domain, phone, alt_phones, mx_status "
            f"FROM safe_contacts WHERE id IN ({ph})",
            tuple(clean_ids),
        ).fetchall()
        for r in rows:
            em = (r["email"] or "").strip()
            dom = (r["email_domain"] or "").strip().lower()
            phone = (r["phone"] or "").strip()
            all_em = _merge_csv_list(em, r["alt_emails"])
            all_ph = _merge_csv_list(phone, r["alt_phones"])
            name = f"{(r['first_name'] or '').strip()} {(r['last_name'] or '').strip()}".strip()
            is_corp = bool(dom and dom not in _FREEMAIL)
            if not name:
                name = dom.split(".", 1)[0].replace("-", " ").title() if is_corp else (em.split("@", 1)[0] if "@" in em else phone or f"Contact #{r['id']}")

            existing = None
            if is_corp:
                existing = conn.execute(
                    f"SELECT id, emails, phones FROM {target_table} WHERE LOWER(COALESCE(domains,'')) LIKE ? LIMIT 1",
                    (f"%{dom}%",),
                ).fetchone()

            if existing is not None:
                conn.execute(
                    f"UPDATE {target_table} SET emails=?, phones=? WHERE id=?",
                    (_merge_csv_list(existing["emails"], all_em), _merge_csv_list(existing["phones"], all_ph), existing["id"]),
                )
                merged += 1
            else:
                conn.execute(
                    f"INSERT INTO {target_table} ("
                    "legal_name, brn, vat_no, is_vat_active, district, conglomerate, phones, domains, emails, "
                    "whatsapp, social_links, mx_valid, enriched_at, lifecycle_status, breach_exposure_json, "
                    "osint_enriched_at, remediation_status, enrichment_confidence, enrichment_source, "
                    "breach_exposed_flag, manual_lock, last_remediated_at, osint_audit_log, executive_title, corporate_story"
                    ") VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        name, "", "", 0, default_district, "", all_ph, dom if is_corp else "", all_em,
                        "", "", 1 if (r["mx_status"] or "") == "valid" else 0, now, "active", "",
                        "", "", 0.8 if is_corp else 0.5, "moved_from_safe_contacts",
                        0, 0, "", "", "", f"Moved from safe_contacts #{r['id']} on {now}.",
                    ),
                )
                inserted += 1
            moved_ids.append(int(r["id"]))

        if moved_ids:
            mph = ",".join("?" for _ in moved_ids)
            conn.execute(f"DELETE FROM safe_contacts WHERE id IN ({mph})", tuple(moved_ids))
        conn.commit()
    return {"moved": len(moved_ids), "inserted": inserted, "merged": merged}
