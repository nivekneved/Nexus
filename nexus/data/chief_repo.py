"""Data-access repository for Chief-of-Staff operational diagnostics & revenue intelligence."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from nexus.core.db_path import get_mau_db_path
from nexus.data.db import fetch_all, fetch_one

MAU_DB = get_mau_db_path()


def list_unpaid_invoices(db_path: Path = MAU_DB) -> list[dict[str, Any]]:
    """Return unpaid/pending/overdue invoices from financial_documents."""
    if not db_path.exists():
        return []
    return fetch_all(
        """SELECT id, doc_number, client_name, client_email, issue_date, due_date, total_mur, status
           FROM financial_documents
           WHERE lower(coalesce(doc_type,'')) = 'invoice'
             AND lower(coalesce(status,'')) NOT IN ('paid', 'cancelled', 'void')
           ORDER BY due_date ASC, id DESC""",
        db_path=db_path,
    )


def get_cashflow_totals(db_path: Path = MAU_DB) -> dict[str, Any]:
    """Return verified collected cash, active MRR, and open quote counts."""
    if not db_path.exists():
        return {"collected_mur": 0.0, "tx_count": 0, "active_mrr_mur": 0.0, "open_quotes": 0, "open_quotes_mur": 0.0}
    tx = fetch_one("SELECT COUNT(*) AS cnt, COALESCE(SUM(amount_mur), 0) AS total FROM transactions_ledger", db_path=db_path) or {}
    mrr = fetch_one("SELECT COALESCE(SUM(retainer_mur), 0) AS mrr FROM products_catalog WHERE lower(coalesce(status,'')) != 'archived'", db_path=db_path) or {}
    quotes = fetch_one(
        "SELECT COUNT(*) AS cnt, COALESCE(SUM(total_mur), 0) AS total FROM financial_documents "
        "WHERE lower(coalesce(doc_type,'')) = 'quote' AND lower(coalesce(status,'')) NOT IN ('converted', 'cancelled', 'rejected')",
        db_path=db_path,
    ) or {}
    return {
        "collected_mur": float(tx.get("total") or 0.0),
        "tx_count": int(tx.get("cnt") or 0),
        "active_mrr_mur": float(mrr.get("mrr") or 0.0),
        "open_quotes": int(quotes.get("cnt") or 0),
        "open_quotes_mur": float(quotes.get("total") or 0.0),
    }


def list_sites_and_unresolved_incidents(db_path: Path = MAU_DB) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return all client_sites and unresolved site_incidents."""
    if not db_path.exists():
        return [], []
    sites = fetch_all("SELECT slug, name, domain, status, last_http_status, last_latency_ms, pause_reason FROM client_sites ORDER BY id ASC", db_path=db_path)
    incidents = fetch_all(
        "SELECT id, site_slug, severity, summary, detected_at FROM site_incidents WHERE resolved_at IS NULL OR resolved_at = '' ORDER BY id DESC LIMIT 25",
        db_path=db_path,
    )
    return sites, incidents
