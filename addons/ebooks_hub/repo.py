"""
SQLite repository for Ebooks & Digital IP Hub addon.
"""
from __future__ import annotations

from contextlib import closing
import sqlite3
from typing import Any

from nexus.core.db_path import get_mau_db_path

EBOOK_SQL_FILTER = (
    "lower(COALESCE(type, '')) LIKE '%ebook%' "
    "OR lower(COALESCE(type, '')) LIKE '%pdf%' "
    "OR lower(COALESCE(type, '')) LIKE '%lead magnet%' "
    "OR id IN ('lose_weight_or_stay_fat','human_operating_manual',"
    "'nine_swallow_nutrition_guide','swallow_recipe_vault','baking_cup_cheat_sheet')"
)


def _ebook_sales_metrics(conn: sqlite3.Connection, ebook_id: str, title: str) -> dict[str, Any]:
    """Compute verified sales count and MUR revenue for one ebook from transactions_ledger."""
    tokens = [t for t in [ebook_id.lower(), title.lower()[:28]] if len(t) >= 4]
    if not tokens:
        return {"sales_count": 0, "revenue_mur": 0.0}
    has_ledger = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='transactions_ledger'"
    ).fetchone()
    if not has_ledger:
        return {"sales_count": 0, "revenue_mur": 0.0}
    rows = conn.execute(
        "SELECT description, amount_mur FROM transactions_ledger"
    ).fetchall()
    sales_count = 0
    revenue_mur = 0.0
    for desc, amt in rows:
        low = str(desc or "").lower()
        if any(tok in low for tok in tokens):
            sales_count += 1
            revenue_mur += float(amt or 0)
    return {"sales_count": sales_count, "revenue_mur": round(revenue_mur, 2)}


def list_ebooks_with_sales() -> list[dict[str, Any]]:
    """Return proprietary ebook rows enriched with verified ledger sales metrics."""
    db_path = get_mau_db_path()
    if not db_path.exists():
        return []
    out: list[dict[str, Any]] = []
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        conn.row_factory = sqlite3.Row
        has_catalog = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='products_catalog'"
        ).fetchone()
        if not has_catalog:
            return []
        rows = conn.execute(
            f"SELECT id, name, client, type, setup_fee_mur, buyout_mur, domain, status "
            f"FROM products_catalog WHERE {EBOOK_SQL_FILTER} ORDER BY setup_fee_mur DESC, name ASC"
        ).fetchall()
        for r in rows:
            item = dict(r)
            sales = _ebook_sales_metrics(conn, item["id"], item["name"])
            item["sales_count"] = sales["sales_count"]
            item["revenue_mur"] = sales["revenue_mur"]
            out.append(item)
    return out


def list_ebooks_for_live_check(ebook_id: str = "") -> list[dict[str, Any]]:
    """Fetch ebook id/name/domain rows targeted for live checkout probing."""
    db_path = get_mau_db_path()
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        conn.row_factory = sqlite3.Row
        if ebook_id:
            rows = conn.execute(
                "SELECT id, name, domain FROM products_catalog WHERE id = ?",
                (ebook_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                f"SELECT id, name, domain FROM products_catalog WHERE {EBOOK_SQL_FILTER}"
            ).fetchall()
        return [dict(r) for r in rows]


def update_ebook_statuses(updates: list[tuple[str, str]]) -> None:
    """Persist (status, id) updates in products_catalog in one transaction."""
    if not updates:
        return
    db_path = get_mau_db_path()
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        conn.executemany("UPDATE products_catalog SET status = ? WHERE id = ?", updates)
        conn.commit()


def upsert_ebook(
    slug: str,
    title: str,
    category: str,
    price_mur: float,
    buyout_mur: float,
    checkout_url: str,
    status: str,
    owner: str = "",
) -> None:
    """Create or replace a proprietary ebook or lead magnet in products_catalog."""
    db_path = get_mau_db_path()
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO products_catalog "
            "(id, name, client, type, setup_fee_mur, retainer_mur, buyout_mur, domain, status, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))",
            (
                slug,
                title,
                owner,
                category,
                float(price_mur),
                0.0,
                float(buyout_mur),
                checkout_url,
                status,
            ),
        )
        conn.commit()


def delete_ebook(ebook_id: str) -> int:
    """Delete an ebook record from products_catalog and return deleted row count."""
    db_path = get_mau_db_path()
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        cur = conn.execute("DELETE FROM products_catalog WHERE id = ?", (ebook_id,))
        conn.commit()
        return cur.rowcount
