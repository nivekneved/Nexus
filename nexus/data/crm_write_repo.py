"""Write & query repository for Dashboard metrics, Products, Transactions, and CRM Entities."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from nexus.core.db_path import get_mau_db_path
from nexus.data.db import execute_write, fetch_all, fetch_one, get_connection

MAU_DB = get_mau_db_path()


def get_dashboard_metrics_raw(db_path: Path = MAU_DB) -> dict[str, Any]:
    entities_total = int((fetch_one("SELECT COUNT(*) AS c FROM entities", db_path=db_path) or {}).get("c") or 0)
    osint_ready = int((fetch_one(
        "SELECT COUNT(*) AS c FROM entities WHERE coalesce(trim(legal_name),'') != '' "
        "AND (coalesce(trim(phones),'') != '' OR coalesce(trim(whatsapp),'') != '' OR coalesce(trim(emails),'') != '')",
        db_path=db_path,
    ) or {}).get("c") or 0)
    missing_socials = int((fetch_one(
        "SELECT COUNT(*) AS c FROM entities WHERE coalesce(trim(legal_name),'') != '' "
        "AND (coalesce(trim(phones),'') != '' OR coalesce(trim(whatsapp),'') != '' OR coalesce(trim(emails),'') != '') "
        "AND (social_links IS NULL OR trim(social_links)='' OR trim(social_links)='{}')",
        db_path=db_path,
    ) or {}).get("c") or 0)
    tx_row = fetch_one("SELECT COUNT(*) AS cnt, COALESCE(SUM(amount_mur), 0) AS total FROM transactions_ledger", db_path=db_path) or {}
    prod_rows = fetch_all("SELECT type, retainer_mur FROM products_catalog", db_path=db_path)
    kreol_count = int((fetch_one("SELECT COUNT(*) AS c FROM kreol_dict", db_path=db_path) or {}).get("c") or 0)
    hom_rules_count = int((fetch_one("SELECT COUNT(*) AS c FROM human_operating_manual", db_path=db_path) or {}).get("c") or 0)
    entities_phones = int((fetch_one("SELECT COUNT(*) AS c FROM entities WHERE coalesce(trim(phones),'') != ''", db_path=db_path) or {}).get("c") or 0)
    entities_emails = int((fetch_one("SELECT COUNT(*) AS c FROM entities WHERE coalesce(trim(emails),'') != ''", db_path=db_path) or {}).get("c") or 0)
    entities_domains = int((fetch_one("SELECT COUNT(*) AS c FROM entities WHERE coalesce(trim(domains),'') != ''", db_path=db_path) or {}).get("c") or 0)
    entities_brn = int((fetch_one("SELECT COUNT(*) AS c FROM entities WHERE coalesce(trim(brn),'') != ''", db_path=db_path) or {}).get("c") or 0)
    try:
        intl_total = int((fetch_one("SELECT COUNT(*) AS c FROM international_entities", db_path=db_path) or {}).get("c") or 0)
        intl_phones = int((fetch_one("SELECT COUNT(*) AS c FROM international_entities WHERE coalesce(trim(phones),'') != ''", db_path=db_path) or {}).get("c") or 0)
    except Exception:
        intl_total, intl_phones = 0, 0
    try:
        safe_total = int((fetch_one("SELECT COUNT(*) AS c FROM safe_contacts", db_path=db_path) or {}).get("c") or 0)
    except Exception:
        safe_total = 0
    try:
        mra_vat_total = int((fetch_one("SELECT COUNT(*) AS c FROM mra_vat_registry", db_path=db_path) or {}).get("c") or 0)
    except Exception:
        mra_vat_total = 0
    return {
        "entities_total": entities_total,
        "entities_phones": entities_phones,
        "entities_emails": entities_emails,
        "entities_domains": entities_domains,
        "entities_brn": entities_brn,
        "intl_total": intl_total,
        "intl_phones": intl_phones,
        "safe_total": safe_total,
        "mra_vat_total": mra_vat_total,
        "osint_ready": osint_ready,
        "missing_socials": missing_socials,
        "tx_count": int(tx_row.get("cnt") or 0),
        "tx_total_mur": float(tx_row.get("total") or 0.0),
        "prod_rows": prod_rows,
        "kreol_count": kreol_count,
        "hom_rules_count": hom_rules_count,
    }


def update_product_pricing(pid: str, setup_fee: float, retainer: float, buyout: float, notes: str, now_str: str, db_path: Path = MAU_DB) -> int:
    with get_connection(db_path=db_path, row_factory=False) as conn:
        if notes:
            cur = conn.execute(
                "UPDATE products_catalog SET setup_fee_mur = ?, retainer_mur = ?, buyout_mur = ?, pitch_en = ?, updated_at = ? "
                "WHERE lower(id) = ? OR lower(id) LIKE ?;",
                (setup_fee, retainer, buyout, notes, now_str, pid, f"%{pid}%"),
            )
        else:
            cur = conn.execute(
                "UPDATE products_catalog SET setup_fee_mur = ?, retainer_mur = ?, buyout_mur = ?, updated_at = ? "
                "WHERE lower(id) = ? OR lower(id) LIKE ?;",
                (setup_fee, retainer, buyout, now_str, pid, f"%{pid}%"),
            )
        conn.execute(
            "UPDATE deal_room_offers SET setup_fee_mur = ?, retainer_mur = ?, buyout_mur = ?, updated_at = ? WHERE lower(asset_name) LIKE ?;",
            (setup_fee, retainer, buyout, now_str, f"%{pid}%"),
        )
        conn.commit()
        return cur.rowcount


def add_transaction_row(tx_date: str, client_name: str, description: str, amount_mur: float, provider: str, tx_ref: str, db_path: Path = MAU_DB) -> str | None:
    """Insert transaction or return existing tx_ref if duplicate on same date + amount."""
    with get_connection(db_path=db_path, row_factory=False) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS transactions_ledger (
                id INTEGER PRIMARY KEY AUTOINCREMENT, tx_date TEXT, client_name TEXT,
                description TEXT, amount_mur REAL, provider TEXT, tx_ref TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );"""
        )
        dupe = conn.execute(
            """SELECT id, tx_ref FROM transactions_ledger
               WHERE lower(trim(client_name)) = lower(trim(?)) AND tx_date = ? AND ABS(COALESCE(amount_mur, 0) - ?) < 0.01""",
            (client_name, tx_date, amount_mur),
        ).fetchone()
        if dupe:
            return str(dupe[1])
        conn.execute(
            "INSERT INTO transactions_ledger (tx_date, client_name, description, amount_mur, provider, tx_ref) VALUES (?, ?, ?, ?, ?, ?);",
            (tx_date, client_name, description, amount_mur, provider, tx_ref),
        )
        conn.commit()
        return None


def update_transaction_row(tx_id: int, tx_date: str, client_name: str, description: str, amount_mur: float, provider: str, tx_ref: str, db_path: Path = MAU_DB) -> int:
    with get_connection(db_path=db_path, row_factory=False) as conn:
        cur = conn.execute(
            "UPDATE transactions_ledger SET tx_date = ?, client_name = ?, description = ?, amount_mur = ?, provider = ?, tx_ref = ? WHERE id = ?",
            (tx_date, client_name, description, amount_mur, provider, tx_ref, tx_id),
        )
        conn.commit()
        return cur.rowcount


def delete_transaction_row(tx_id: int, db_path: Path = MAU_DB) -> int:
    with get_connection(db_path=db_path, row_factory=False) as conn:
        cur = conn.execute("DELETE FROM transactions_ledger WHERE id = ?", (tx_id,))
        conn.commit()
        return cur.rowcount


def upsert_product_catalog_row(
    pid: str, name: str, ptype: str, domain: str, client: str,
    setup_fee: float, retainer: float, buyout: float, status: str,
    pitch_en: str | None, register_site: bool, now_str: str, db_path: Path = MAU_DB,
) -> None:
    with get_connection(db_path=db_path, row_factory=False) as conn:
        exists = conn.execute("SELECT 1 FROM products_catalog WHERE id = ?", (pid,)).fetchone()
        if exists:
            if pitch_en is not None:
                conn.execute(
                    "UPDATE products_catalog SET name=?, type=?, domain=?, client=?, setup_fee_mur=?, retainer_mur=?, buyout_mur=?, status=?, pitch_en=?, updated_at=? WHERE id=?",
                    (name, ptype, domain, client, setup_fee, retainer, buyout, status, pitch_en, now_str, pid),
                )
            else:
                conn.execute(
                    "UPDATE products_catalog SET name=?, type=?, domain=?, client=?, setup_fee_mur=?, retainer_mur=?, buyout_mur=?, status=?, updated_at=? WHERE id=?",
                    (name, ptype, domain, client, setup_fee, retainer, buyout, status, now_str, pid),
                )
        else:
            stack = f"{ptype or 'Web App'} · Sovereign Stack"
            p_en = pitch_en or f"{name} for {client or 'Client'}."
            p_fr = f"{name} pour {client or 'Client'}."
            conn.execute(
                "INSERT INTO products_catalog (id, name, type, domain, client, tech_stack, status, setup_fee_mur, retainer_mur, buyout_mur, pitch_en, pitch_fr, gumroad_url, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?)",
                (pid, name, ptype, domain, client, stack, status, setup_fee, retainer, buyout, p_en, p_fr, now_str),
            )
        if register_site and domain.strip():
            raw_dom = domain.strip()
            site_url = raw_dom if raw_dom.startswith(("http://", "https://")) else f"https://{raw_dom}"
            dom_host = raw_dom.replace("https://", "").replace("http://", "").split("/")[0]
            conn.execute(
                "INSERT OR REPLACE INTO client_sites (slug, name, domain, url, health_url, control_url, stack, secret_env_key, status, pause_reason, paused_at) "
                "VALUES (?, ?, ?, ?, ?, '', 'web', ?, 'active', '', '')",
                (pid, name, dom_host, site_url, site_url, f"SITE_SECRET_{pid.upper()}"),
            )
        conn.commit()


def delete_product_catalog_row(product_id: str, db_path: Path = MAU_DB) -> int:
    with get_connection(db_path=db_path, row_factory=False) as conn:
        cur = conn.execute("DELETE FROM products_catalog WHERE id = ?", (product_id,))
        conn.execute("DELETE FROM client_sites WHERE slug = ?", (product_id,))
        conn.commit()
        return cur.rowcount


def list_transactions_rows(limit: int = 100, db_path: Path = MAU_DB) -> list[dict[str, Any]]:
    tbl = fetch_one("SELECT name FROM sqlite_master WHERE type='table' AND name='transactions_ledger'", db_path=db_path)
    if not tbl:
        return []
    return fetch_all(
        "SELECT id, tx_date, client_name, description, amount_mur, provider, tx_ref, created_at "
        "FROM transactions_ledger ORDER BY tx_date DESC, id DESC LIMIT ?",
        (int(limit),),
        db_path=db_path,
    )


def count_entities_total(db_path: Path = MAU_DB) -> int:
    row = fetch_one("SELECT count(*) AS cnt FROM entities;", db_path=db_path)
    return int(row["cnt"]) if row else 0


def query_clients_directory(q_clean: str, dist_clean: str, sort_by: str, limit: int, offset: int, db_path: Path = MAU_DB) -> tuple[int, list[dict[str, Any]]]:
    sql = (
        "SELECT id, legal_name, brn, district, emails, phones, whatsapp, domains, social_links, enriched_at, "
        "COALESCE(executive_title, 'Business Owner & CEO') as executive_title, "
        "COALESCE(corporate_story, 'Verified Mauritian corporate entity.') as corporate_story FROM entities WHERE 1=1"
    )
    params: list[Any] = []
    if q_clean:
        sql += " AND (lower(legal_name) LIKE ? OR lower(domains) LIKE ? OR lower(emails) LIKE ?)"
        params.extend([f"%{q_clean}%", f"%{q_clean}%", f"%{q_clean}%"])
    if dist_clean:
        sql += " AND lower(district) LIKE ?"
        params.append(f"%{dist_clean}%")
    valid_sorts = {"legal_name": "legal_name ASC", "district": "district ASC", "enriched_at": "enriched_at DESC", "id": "id DESC"}
    order_clause = valid_sorts.get(sort_by, "legal_name ASC")
    total_row = fetch_one(f"SELECT count(*) AS cnt FROM ({sql});", tuple(params), db_path=db_path)
    total = int(total_row["cnt"]) if total_row else 0
    rows = fetch_all(f"{sql} ORDER BY {order_clause} LIMIT ? OFFSET ?;", tuple(params + [limit, offset]), db_path=db_path)
    return total, rows


def upsert_entity_intake(clean_name: str, district: str, clean_dom: str, clean_email: str, clean_phone: str, db_path: Path = MAU_DB) -> None:
    execute_write(
        """INSERT INTO entities (legal_name, district, domains, emails, phones, updated_at)
           VALUES (?, ?, ?, ?, ?, datetime('now'))
           ON CONFLICT(legal_name) DO UPDATE SET
           domains = COALESCE(NULLIF(excluded.domains, ''), entities.domains),
           emails = COALESCE(NULLIF(excluded.emails, ''), entities.emails),
           phones = COALESCE(NULLIF(excluded.phones, ''), entities.phones),
           updated_at = datetime('now');""",
        (clean_name, district, clean_dom, clean_email, clean_phone),
        db_path=db_path,
    )


def create_entity_record(legal_name: str, executive_title: str, brn: str, district: str, domains: str, emails: str, phones: str, whatsapp: str, social_links: str, corporate_story: str, db_path: Path = MAU_DB) -> int:
    return execute_write(
        "INSERT INTO entities (legal_name, executive_title, brn, district, domains, emails, phones, whatsapp, social_links, corporate_story, enriched_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))",
        (legal_name, executive_title, brn, district, domains, emails, phones, whatsapp, social_links, corporate_story),
        db_path=db_path,
    )


def update_entity_record(eid: int, legal_name: str, executive_title: str, brn: str, district: str, domains: str, emails: str, phones: str, whatsapp: str, social_links: str, corporate_story: str, db_path: Path = MAU_DB) -> None:
    execute_write(
        "UPDATE entities SET legal_name=?, executive_title=?, brn=?, district=?, domains=?, emails=?, phones=?, whatsapp=?, social_links=?, corporate_story=?, enriched_at=datetime('now') WHERE id=?",
        (legal_name, executive_title, brn, district, domains, emails, phones, whatsapp, social_links, corporate_story, eid),
        db_path=db_path,
    )


def delete_entity_record(eid: int, db_path: Path = MAU_DB) -> None:
    execute_write("DELETE FROM entities WHERE id = ?", (eid,), db_path=db_path)


def batch_delete_entities(ids: list[int], db_path: Path = MAU_DB) -> None:
    placeholders = ",".join(["?"] * len(ids))
    execute_write(f"DELETE FROM entities WHERE id IN ({placeholders})", tuple(ids), db_path=db_path)
