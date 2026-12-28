"""
Ebooks & Digital IP Hub Addon Router (/api/addons/ebooks_hub/*).
"""
from __future__ import annotations

from contextlib import closing
from pathlib import Path
import re
import sqlite3
import time
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from nexus.core.db_path import ROOT_DIR, get_mau_db_path
from nexus.core.http_pool import http_get
from services.gumroad_mcp_client import GumroadMCPClient
from addons.ebooks_hub.tools import build_ebook_funnel, resolve_ebook_assets

router = APIRouter(prefix="/api/addons/ebooks_hub", tags=["ebooks_hub"])

_EBOOK_SQL_FILTER = (
    "lower(COALESCE(type, '')) LIKE '%ebook%' "
    "OR lower(COALESCE(type, '')) LIKE '%pdf%' "
    "OR lower(COALESCE(type, '')) LIKE '%lead magnet%' "
    "OR id IN ('lose_weight_or_stay_fat','human_operating_manual',"
    "'nine_swallow_nutrition_guide','swallow_recipe_vault','baking_cup_cheat_sheet')"
)


class EbookFunnelReq(BaseModel):
    ebook_title: str = Field(min_length=2)
    price_usd: float = Field(default=15.0, ge=0.0)


class EbookCreateReq(BaseModel):
    id: str = ""
    title: str = Field(min_length=2)
    category: str = "Proprietary Ebook Product"
    price_mur: float = Field(default=690.0, ge=0.0)
    buyout_mur: float = Field(default=4600.0, ge=0.0)
    checkout_url: str = ""
    status: str = "Online"


class EbookCheckLiveReq(BaseModel):
    ebook_id: str = ""


def _ebook_sales_metrics(conn: sqlite3.Connection, ebook_id: str, title: str) -> dict[str, Any]:
    """Compute verified sales count and MUR revenue for one ebook from transactions_ledger."""
    tokens = [t for t in [ebook_id.lower(), title.lower()[:28]] if len(t) >= 4]
    if not tokens:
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


def _probe_checkout_url(url: str) -> dict[str, Any]:
    """Probe live Gumroad/Beacons checkout URL via shared HTTP pool."""
    target = (url or "").strip()
    if not target:
        return {"live": False, "http_status": 0, "latency_ms": 0, "note": "No checkout URL"}
    t0 = time.perf_counter()
    try:
        r = http_get(target, headers={"User-Agent": "aiDeven-EbookMonitor/1.0"}, timeout=7.0)
        lat = int((time.perf_counter() - t0) * 1000)
        body_low = (r.text or "")[:4000].lower()
        unavailable = any(tok in body_low for tok in ("product not found", "no longer available", "page not found"))
        live = (200 <= r.status_code < 400) and not unavailable
        note = "Available for purchase" if live else f"Unavailable (HTTP {r.status_code})"
        return {"live": live, "http_status": r.status_code, "latency_ms": lat, "note": note}
    except Exception as exc:
        lat = int((time.perf_counter() - t0) * 1000)
        return {"live": False, "http_status": 0, "latency_ms": lat, "note": str(exc)[:120]}


@router.get("/catalog")
def api_ebooks_catalog() -> dict[str, Any]:
    """Return all proprietary ebooks from mau.db enriched with PDFs, sales stats, and MCB Juice links."""
    db_path = get_mau_db_path()
    ebooks: list[dict[str, Any]] = []
    if db_path.exists():
        with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                f"SELECT id, name, client, type, setup_fee_mur, buyout_mur, domain, status "
                f"FROM products_catalog WHERE {_EBOOK_SQL_FILTER} ORDER BY setup_fee_mur DESC, name ASC"
            ).fetchall()
            for r in rows:
                item = dict(r)
                assets = resolve_ebook_assets(item["id"])
                sales = _ebook_sales_metrics(conn, item["id"], item["name"])
                price_mur = float(item.get("setup_fee_mur") or 0)
                slug_ref = re.sub(r"[^A-Z0-9]", "", item["id"].upper())[:10] or "EBOOK"
                mcb_juice = (
                    f"mcbjuice://pay?phone=+23058169420&amount={int(price_mur)}&ref={slug_ref}"
                    if price_mur > 0
                    else ""
                )
                item.update({
                    "price_mur": price_mur,
                    "buyout_mur": float(item.get("buyout_mur") or 0),
                    "is_free": price_mur <= 0,
                    "pdf_url": assets["pdf_url"],
                    "sales_page_url": assets["sales_page_url"],
                    "checkout_url": item.get("domain") or "",
                    "mcb_juice_link": mcb_juice,
                    "sales_count": sales["sales_count"],
                    "revenue_mur": sales["revenue_mur"],
                })
                ebooks.append(item)

    paid_count = sum(1 for e in ebooks if not e["is_free"])
    free_count = sum(1 for e in ebooks if e["is_free"])
    pdf_ready = sum(1 for e in ebooks if e["pdf_url"])
    total_revenue_mur = round(sum(float(e.get("revenue_mur") or 0) for e in ebooks), 2)
    gumroad_status = GumroadMCPClient().get_status()
    return {
        "ok": True,
        "count": len(ebooks),
        "paid_count": paid_count,
        "free_count": free_count,
        "pdf_ready_count": pdf_ready,
        "total_revenue_mur": total_revenue_mur,
        "gumroad": gumroad_status,
        "ebooks": ebooks,
    }


@router.post("/check-live")
def api_ebooks_check_live(req: EbookCheckLiveReq) -> dict[str, Any]:
    """Probe live purchase URLs for one or all ebooks and persist status in mau.db."""
    db_path = get_mau_db_path()
    results: list[dict[str, Any]] = []
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        conn.row_factory = sqlite3.Row
        if req.ebook_id:
            rows = conn.execute(
                "SELECT id, name, domain FROM products_catalog WHERE id = ?",
                (req.ebook_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                f"SELECT id, name, domain FROM products_catalog WHERE {_EBOOK_SQL_FILTER}"
            ).fetchall()
        for r in rows:
            probe = _probe_checkout_url(r["domain"] or "")
            new_status = "Online" if probe["live"] else f"Offline ({probe['http_status']})"
            conn.execute("UPDATE products_catalog SET status = ? WHERE id = ?", (new_status, r["id"]))
            results.append({"id": r["id"], "name": r["name"], "url": r["domain"] or "", **probe, "status": new_status})
        conn.commit()
    live_count = sum(1 for x in results if x["live"])
    return {"ok": True, "checked": len(results), "live_count": live_count, "results": results}


@router.post("/funnel")
def api_ebooks_funnel(req: EbookFunnelReq) -> dict[str, Any]:
    """Generate a 5-day EN/FR email funnel + Gumroad & MCB Juice checkout links."""
    return build_ebook_funnel(ebook_title=req.ebook_title, price_usd=req.price_usd)


@router.post("/create")
def api_ebooks_create(req: EbookCreateReq) -> dict[str, Any]:
    """Create or update a proprietary ebook or lead magnet in mau.db products_catalog."""
    slug = (req.id or "").strip() or re.sub(r"[^a-z0-9]+", "_", req.title.lower()).strip("_")[:48] or "new_ebook"
    db_path = get_mau_db_path()
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO products_catalog "
            "(id, name, client, type, setup_fee_mur, retainer_mur, buyout_mur, domain, status, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))",
            (
                slug,
                req.title.strip(),
                "Deven Pawaray",
                req.category.strip() or "Proprietary Ebook Product",
                float(req.price_mur),
                0.0,
                float(req.buyout_mur),
                req.checkout_url.strip(),
                req.status.strip() or "Online",
            ),
        )
        conn.commit()
    return {"ok": True, "id": slug, "title": req.title.strip(), "price_mur": float(req.price_mur)}


@router.delete("/{ebook_id}")
def api_ebooks_delete(ebook_id: str) -> dict[str, Any]:
    """Delete an ebook record from mau.db products_catalog."""
    db_path = get_mau_db_path()
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        cur = conn.execute("DELETE FROM products_catalog WHERE id = ?", (ebook_id,))
        conn.commit()
    return {"ok": cur.rowcount > 0, "deleted_id": ebook_id, "deleted": cur.rowcount}
