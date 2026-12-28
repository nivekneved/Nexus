"""Repository for CRM entities, products catalog, transactions, and client-detail queries."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from nexus.core.db_path import get_mau_db_path
from nexus.data.db import fetch_all, fetch_one

MAU_DB = get_mau_db_path()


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
