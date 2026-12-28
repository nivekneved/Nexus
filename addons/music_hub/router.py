"""
Music & Sync Licensing Hub Addon Router (/api/addons/music_hub/*).
"""
from __future__ import annotations

from contextlib import closing
import re
import sqlite3
import time
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from nexus.core.db_path import get_mau_db_path
from nexus.core.http_pool import http_get

router = APIRouter(prefix="/api/addons/music_hub", tags=["music_hub"])

_SEED_RELEASES: tuple[dict[str, Any], ...] = (
    {"id": "vibgyor", "title": "Vibgyor", "artist": "The Hypercubes", "format": "Album (13 tracks)", "release_date": "2004-01-01", "status": "Delivered", "upc": "634479688126", "url": "https://music.apple.com/my/album/vibgyor/6018267?l=ms", "price_mur": 1150.0, "live_status": "Online"},
    {"id": "krafted", "title": "Krafted", "artist": "The Hypercubes", "format": "Album (14 tracks)", "release_date": "2005-01-01", "status": "Delivered", "upc": "634479137747", "url": "https://www.last.fm/music/The+Hypercubes/Krafted", "price_mur": 1150.0, "live_status": "Online"},
    {"id": "kennys_blues", "title": "Kenny's Blues", "artist": "The Hypercubes feat Tiny Kenny", "format": "Single (1 track)", "release_date": "2010-08-07", "status": "In Review", "upc": "885767757097", "url": "https://members.cdbaby.com/releases/hypercubes1/overview", "price_mur": 46.0, "live_status": "Pending"},
    {"id": "out_of_the_cube", "title": "Out of the cube", "artist": "The Hypercubes", "format": "Album", "release_date": "2009-01-01", "status": "Draft", "upc": "", "url": "https://members.cdbaby.com/releases/TheHypercubes1", "price_mur": 1150.0, "live_status": "Draft"},
    {"id": "retro_electro", "title": "Retro Electro", "artist": "Nicky C", "format": "Album (12 songs)", "release_date": "2008-08-08", "status": "Draft", "upc": "", "url": "https://members.cdbaby.com/releases/nickyc", "price_mur": 1150.0, "live_status": "Draft"},
    {"id": "in_between_the_lights", "title": "In between the lights", "artist": "The Hypercubes", "format": "Album", "release_date": "2008-05-05", "status": "Draft", "upc": "", "url": "https://members.cdbaby.com/releases/hypercubes3", "price_mur": 1150.0, "live_status": "Draft"},
    {"id": "technology", "title": "Technology", "artist": "Various Artists", "format": "Album", "release_date": "2008-08-08", "status": "Draft", "upc": "", "url": "https://members.cdbaby.com/releases/technology", "price_mur": 1150.0, "live_status": "Draft"},
    {"id": "genetics", "title": "Genetics", "artist": "Neo", "format": "Album", "release_date": "2003-03-03", "status": "Draft", "upc": "", "url": "https://members.cdbaby.com/releases/neo7", "price_mur": 1150.0, "live_status": "Draft"},
)


def _ensure_music_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS music_releases (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            artist TEXT NOT NULL DEFAULT 'The Hypercubes',
            format TEXT DEFAULT 'Album',
            release_date TEXT DEFAULT '',
            status TEXT DEFAULT 'Draft',
            upc TEXT DEFAULT '',
            url TEXT DEFAULT '',
            price_mur REAL DEFAULT 1150.0,
            live_status TEXT DEFAULT 'Unchecked',
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cnt = conn.execute("SELECT COUNT(*) FROM music_releases").fetchone()[0]
    if cnt == 0:
        for r in _SEED_RELEASES:
            conn.execute(
                "INSERT INTO music_releases (id, title, artist, format, release_date, status, upc, url, price_mur, live_status) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (r["id"], r["title"], r["artist"], r["format"], r["release_date"], r["status"], r["upc"], r["url"], r["price_mur"], r["live_status"]),
            )
    conn.commit()


def _music_sales_metrics(conn: sqlite3.Connection, title: str) -> dict[str, Any]:
    tok = (title or "").strip().lower()
    if len(tok) < 3:
        return {"sales_count": 0, "revenue_mur": 0.0}
    rows = conn.execute("SELECT description, amount_mur FROM transactions_ledger").fetchall()
    cnt = 0
    rev = 0.0
    for desc, amt in rows:
        low = str(desc or "").lower()
        if tok in low or "hypercubes" in low and tok == "vibgyor":
            cnt += 1
            rev += float(amt or 0)
    return {"sales_count": cnt, "revenue_mur": round(rev, 2)}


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
    db_path = get_mau_db_path()
    releases: list[dict[str, Any]] = []
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_music_table(conn)
        rows = conn.execute("SELECT * FROM music_releases ORDER BY release_date DESC, title ASC").fetchall()
        for r in rows:
            item = dict(r)
            sales = _music_sales_metrics(conn, item["title"])
            item["sales_count"] = sales["sales_count"]
            item["revenue_mur"] = sales["revenue_mur"]
            releases.append(item)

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
    db_path = get_mau_db_path()
    results: list[dict[str, Any]] = []
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_music_table(conn)
        if req.release_id:
            rows = conn.execute("SELECT id, title, url FROM music_releases WHERE id = ?", (req.release_id,)).fetchall()
        else:
            rows = conn.execute("SELECT id, title, url FROM music_releases").fetchall()
        for r in rows:
            probe = _probe_music_url(r["url"] or "")
            new_live = "Online" if probe["live"] else f"HTTP {probe['http_status'] or 'ERR'}"
            conn.execute("UPDATE music_releases SET live_status = ?, updated_at = datetime('now') WHERE id = ?", (new_live, r["id"]))
            results.append({"id": r["id"], "title": r["title"], **probe, "live_status": new_live})
        conn.commit()
    live_count = sum(1 for x in results if x["live"])
    return {"ok": True, "checked": len(results), "live_count": live_count, "results": results}


@router.post("/save")
def api_music_save(req: MusicReleaseSaveReq) -> dict[str, Any]:
    """Create or update a music release in mau.db music_releases."""
    slug = (req.id or "").strip() or re.sub(r"[^a-z0-9]+", "_", req.title.lower()).strip("_")[:48] or "release"
    db_path = get_mau_db_path()
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        _ensure_music_table(conn)
        conn.execute(
            "INSERT OR REPLACE INTO music_releases (id, title, artist, format, release_date, status, upc, url, price_mur, live_status, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE((SELECT live_status FROM music_releases WHERE id = ?), 'Unchecked'), datetime('now'))",
            (slug, req.title.strip(), req.artist.strip(), req.format.strip(), req.release_date.strip(), req.status.strip(), req.upc.strip(), req.url.strip(), float(req.price_mur), slug),
        )
        conn.commit()
    return {"ok": True, "id": slug, "title": req.title.strip()}


@router.delete("/{release_id}")
def api_music_delete(release_id: str) -> dict[str, Any]:
    """Delete a music release from mau.db music_releases."""
    db_path = get_mau_db_path()
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        _ensure_music_table(conn)
        cur = conn.execute("DELETE FROM music_releases WHERE id = ?", (release_id,))
        conn.commit()
    return {"ok": cur.rowcount > 0, "deleted_id": release_id, "deleted": cur.rowcount}
