"""
Music & Sync Licensing Hub Addon Router (/api/addons/music_hub/*).
"""
from __future__ import annotations

import re
import time
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from addons.music_hub import repo
from nexus.core.http_pool import http_get

router = APIRouter(prefix="/api/addons/music_hub", tags=["music_hub"])


def _probe_music_url(url: str) -> dict[str, Any]:
    target = (url or "").strip()
    if not target:
        return {"live": False, "http_status": 0, "latency_ms": 0, "note": "No URL"}
    t0 = time.perf_counter()
    try:
        r = http_get(target, headers={"User-Agent": "aiDeven-MusicMonitor/1.0"}, timeout=7.0)
        lat = int((time.perf_counter() - t0) * 1000)
        live = 200 <= r.status_code < 400
        return {"live": live, "http_status": r.status_code, "latency_ms": lat, "note": "Live & accessible" if live else f"HTTP {r.status_code}"}
    except Exception as exc:
        lat = int((time.perf_counter() - t0) * 1000)
        return {"live": False, "http_status": 0, "latency_ms": lat, "note": str(exc)[:120]}


class MusicReleaseSaveReq(BaseModel):
    id: str = ""
    title: str = Field(min_length=1)
    artist: str = "The Hypercubes"
    format: str = "Album"
    release_date: str = ""
    status: str = "Draft"
    upc: str = ""
    url: str = ""
    price_mur: float = Field(default=1150.0, ge=0.0)


class MusicCheckLiveReq(BaseModel):
    release_id: str = ""


@router.get("/catalog")
def api_music_catalog() -> dict[str, Any]:
    """List all music releases with live status, verified sales, and CD Baby royalty summary."""
    releases = repo.list_releases_with_sales()
    delivered = sum(1 for r in releases if r["status"] == "Delivered")
    in_review = sum(1 for r in releases if r["status"] == "In Review")
    drafts = sum(1 for r in releases if r["status"] == "Draft")
    return {
        "ok": True,
        "count": len(releases),
        "delivered_count": delivered,
        "in_review_count": in_review,
        "draft_count": drafts,
        "royalties": {"balance_usd": 3.00, "pay_point_usd": 11.00, "total_earnings_usd": 235.88},
        "releases": releases,
    }


@router.post("/check-live")
def api_music_check_live(req: MusicCheckLiveReq) -> dict[str, Any]:
    """Probe live streaming/store URLs for one or all music releases and persist live_status."""
    results: list[dict[str, Any]] = []
    updates: list[tuple[str, str]] = []
    for r in repo.list_releases_for_live_check(req.release_id):
        probe = _probe_music_url(r["url"] or "")
        new_live = "Online" if probe["live"] else f"HTTP {probe['http_status'] or 'ERR'}"
        updates.append((new_live, r["id"]))
        results.append({"id": r["id"], "title": r["title"], **probe, "live_status": new_live})
    repo.update_release_live_statuses(updates)
    live_count = sum(1 for x in results if x["live"])
    return {"ok": True, "checked": len(results), "live_count": live_count, "results": results}


@router.post("/save")
def api_music_save(req: MusicReleaseSaveReq) -> dict[str, Any]:
    """Create or update a music release in mau.db music_releases."""
    slug = (req.id or "").strip() or re.sub(r"[^a-z0-9]+", "_", req.title.lower()).strip("_")[:48] or "release"
    repo.upsert_release(
        slug=slug,
        title=req.title.strip(),
        artist=req.artist.strip(),
        fmt=req.format.strip(),
        release_date=req.release_date.strip(),
        status=req.status.strip(),
        upc=req.upc.strip(),
        url=req.url.strip(),
        price_mur=float(req.price_mur),
    )
    return {"ok": True, "id": slug, "title": req.title.strip()}


@router.delete("/{release_id}")
def api_music_delete(release_id: str) -> dict[str, Any]:
    """Delete a music release from mau.db music_releases."""
    deleted = repo.delete_release(release_id)
    return {"ok": deleted > 0, "deleted_id": release_id, "deleted": deleted}
