"""
Cashflow Reconciliation & Recurring SLA Invoice Generator (#11 & #12)
---------------------------------------------------------------------
All SQL stays in `nexus/data/`. `generate_recurring_sla_invoices()` defaults
to `dry_run=True` and guards against duplicate monthly invoices.
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Any

from nexus.core.db_path import get_mau_db_path


def _table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {str(r[1]) for r in conn.execute(f'PRAGMA table_info("{table}")').fetchall()}


def get_cashflow_reconciliation_report(
    month: str = "",
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Compare invoices vs verified payments for `month` (YYYY-MM) or all records."""
    target = Path(db_path) if db_path else get_mau_db_path()
    if not target.is_file():
        return {"ok": False, "error": f"Database not found: {target}"}

    month_prefix = (month or "").strip()
    with closing(sqlite3.connect(f"file:{target.as_posix()}?mode=ro", uri=True, timeout=15.0)) as conn:
        conn.row_factory = sqlite3.Row
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}

        invoiced_total = 0.0
        invoice_count = 0
        unpaid_invoices: list[dict[str, Any]] = []
        if "financial_documents" in tables:
            cols = _table_columns(conn, "financial_documents")
            amt_col = "total_mur" if "total_mur" in cols else ("total_amount" if "total_amount" in cols else ("amount_mur" if "amount_mur" in cols else ""))
            date_col = "issue_date" if "issue_date" in cols else ("created_at" if "created_at" in cols else "")
            if amt_col:
                where = ["lower(COALESCE(doc_type,'')) = 'invoice'"]
                params: list[Any] = []
                if month_prefix and date_col:
                    where.append(f'COALESCE("{date_col}","") LIKE ?')
                    params.append(f"{month_prefix}%")
                rows = conn.execute(
                    f'SELECT * FROM financial_documents WHERE {" AND ".join(where)}',
                    tuple(params),
                ).fetchall()
                for r in rows:
                    d = dict(r)
                    amt = float(d.get(amt_col) or 0.0)
                    invoiced_total += amt
                    invoice_count += 1
                    st = str(d.get("status") or "").strip().lower()
                    if st not in ("paid", "settled", "cancelled", "void"):
                        unpaid_invoices.append({
                            "id": d.get("id"),
                            "doc_number": d.get("doc_number") or d.get("ref") or "",
                            "client_name": d.get("client_name") or "",
                            "amount_mur": round(amt, 2),
                            "status": d.get("status") or "unpaid",
                        })

        collected_total = 0.0
        payment_count = 0
        if "transactions_ledger" in tables:
            tcols = _table_columns(conn, "transactions_ledger")
            tamt_col = "amount_mur" if "amount_mur" in tcols else ("amount" if "amount" in tcols else "")
            tdate_col = "tx_date" if "tx_date" in tcols else ("date" if "date" in tcols else ("created_at" if "created_at" in tcols else ""))
            if tamt_col:
                twhere = "1=1"
                tparams: list[Any] = []
                if month_prefix and tdate_col:
                    twhere = f'COALESCE("{tdate_col}","") LIKE ?'
                    tparams.append(f"{month_prefix}%")
                row = conn.execute(
                    f'SELECT COUNT(*), COALESCE(SUM("{tamt_col}"), 0) FROM transactions_ledger WHERE {twhere}',
                    tuple(tparams),
                ).fetchone()
                payment_count = int(row[0] or 0)
                collected_total = float(row[1] or 0.0)

    return {
        "ok": True,
        "month": month_prefix or "ALL",
        "invoice_count": invoice_count,
        "invoiced_total_mur": round(invoiced_total, 2),
        "payment_count": payment_count,
        "collected_total_mur": round(collected_total, 2),
        "gap_mur": round(invoiced_total - collected_total, 2),
        "unpaid_count": len(unpaid_invoices),
        "unpaid_invoices": unpaid_invoices,
    }


def generate_recurring_sla_invoices(
    billing_date: str = "",
    dry_run: bool = True,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Generate idempotent draft invoices from active `sla_contracts` (defaults to `dry_run=True`)."""
    target = Path(db_path) if db_path else get_mau_db_path()
    if not target.is_file():
        return {"ok": False, "error": f"Database not found: {target}"}

    bdate = (billing_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")).strip()
    month_key = bdate[:7]

    with closing(sqlite3.connect(str(target), timeout=30.0)) as conn:
        conn.row_factory = sqlite3.Row
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "sla_contracts" not in tables:
            return {"ok": True, "month": month_key, "dry_run": dry_run, "generated": [], "skipped": []}

        contracts = [dict(r) for r in conn.execute("SELECT * FROM sla_contracts").fetchall()]
        existing_refs: set[str] = set()
        if "financial_documents" in tables:
            fcols = _table_columns(conn, "financial_documents")
            if "doc_number" in fcols:
                existing_refs = {
                    str(r[0])
                    for r in conn.execute("SELECT doc_number FROM financial_documents WHERE doc_number IS NOT NULL").fetchall()
                }

        generated: list[dict[str, Any]] = []
        skipped: list[dict[str, Any]] = []
        for c in contracts:
            cid = c.get("id")
            status = str(c.get("status") or "active").strip().lower()
            if status in ("paused", "cancelled", "terminated", "expired"):
                skipped.append({"contract_id": cid, "reason": f"status={status}"})
                continue
            ref = f"SLA-{month_key}-{cid}"
            if ref in existing_refs:
                skipped.append({"contract_id": cid, "doc_number": ref, "reason": "already_generated"})
                continue
            fee = float(c.get("monthly_fee_mur") or 0.0)
            client_name = str(c.get("client_name") or "").strip()
            item = {
                "contract_id": cid,
                "doc_number": ref,
                "client_name": client_name,
                "platform_name": str(c.get("platform_name") or ""),
                "amount_mur": round(fee, 2),
                "issue_date": bdate,
                "status": "draft",
            }
            if not dry_run and "financial_documents" in tables:
                fcols = _table_columns(conn, "financial_documents")
                insert_map = {
                    "doc_type": "invoice",
                    "doc_number": ref,
                    "client_name": client_name,
                    "total_mur": round(fee, 2),
                    "total_amount": round(fee, 2),
                    "amount_mur": round(fee, 2),
                    "issue_date": bdate,
                    "status": "draft",
                }
                usable = {k: v for k, v in insert_map.items() if k in fcols}
                if usable:
                    col_sql = ", ".join(f'"{k}"' for k in usable)
                    ph_sql = ", ".join("?" for _ in usable)
                    conn.execute(f'INSERT INTO financial_documents ({col_sql}) VALUES ({ph_sql})', tuple(usable.values()))
            generated.append(item)

        if not dry_run and generated:
            conn.commit()

    return {
        "ok": True,
        "month": month_key,
        "dry_run": dry_run,
        "generated": generated,
        "skipped": skipped,
    }
