"""
Ebooks & Digital IP Hub Addon Router (/api/addons/ebooks_hub/*).
"""
from __future__ import annotations

import re
import time
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from addons.ebooks_hub import repo
from addons.ebooks_hub.tools import build_ebook_funnel, resolve_ebook_assets
from nexus.core.http_pool import http_get
from nexus.core.tenant_config import get_juice_phone, get_operator_name
from services.gumroad_mcp_client import GumroadMCPClient

router = APIRouter(prefix="/api/addons/ebooks_hub", tags=["ebooks_hub"])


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
    ebooks: list[dict[str, Any]] = []
    for item in repo.list_ebooks_with_sales():
        assets = resolve_ebook_assets(item["id"])
        price_mur = float(item.get("setup_fee_mur") or 0)
        slug_ref = re.sub(r"[^A-Z0-9]", "", item["id"].upper())[:10] or "EBOOK"
        juice_phone = get_juice_phone()
        mcb_juice = (
            f"mcbjuice://pay?phone={juice_phone}&amount={int(price_mur)}&ref={slug_ref}"
            if (price_mur > 0 and juice_phone)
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
    results: list[dict[str, Any]] = []
    updates: list[tuple[str, str]] = []
    for r in repo.list_ebooks_for_live_check(req.ebook_id):
        probe = _probe_checkout_url(r["domain"] or "")
        new_status = "Online" if probe["live"] else f"Offline ({probe['http_status']})"
        updates.append((new_status, r["id"]))
        results.append({"id": r["id"], "name": r["name"], "url": r["domain"] or "", **probe, "status": new_status})
    repo.update_ebook_statuses(updates)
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
    repo.upsert_ebook(
        slug=slug,
        title=req.title.strip(),
        category=req.category.strip() or "Proprietary Ebook Product",
        price_mur=float(req.price_mur),
        buyout_mur=float(req.buyout_mur),
        checkout_url=req.checkout_url.strip(),
        status=req.status.strip() or "Online",
        owner=get_operator_name(),
    )
    return {"ok": True, "id": slug, "title": req.title.strip(), "price_mur": float(req.price_mur)}


@router.delete("/{ebook_id}")
def api_ebooks_delete(ebook_id: str) -> dict[str, Any]:
    """Delete an ebook record from mau.db products_catalog."""
    deleted = repo.delete_ebook(ebook_id)
    return {"ok": deleted > 0, "deleted_id": ebook_id, "deleted": deleted}
