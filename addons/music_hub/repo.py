"""
SQLite repository for Music & Sync Licensing Hub addon.
"""
from __future__ import annotations

from contextlib import closing
import sqlite3
from typing import Any

from nexus.core.db_path import get_mau_db_path

SEED_RELEASES: tuple[dict[str, Any], ...] = (
    {"id": "vibgyor", "title": "Vibgyor", "artist": "The Hypercubes", "format": "Album (13 tracks)", "release_date": "2004-01-01", "status": "Delivered", "upc": "634479688126", "url": "https://music.apple.com/my/album/vibgyor/6018267?l=ms", "price_mur": 1150.0, "live_status": "Online"},
    {"id": "krafted", "title": "Krafted", "artist": "The Hypercubes", "format": "Album (14 tracks)", "release_date": "2005-01-01", "status": "Delivered", "upc": "634479137747", "url": "https://www.last.fm/music/The+Hypercubes/Krafted", "price_mur": 1150.0, "live_status": "Online"},
    {"id": "kennys_blues", "title": "Kenny's Blues", "artist": "The Hypercubes feat Tiny Kenny", "format": "Single (1 track)", "release_date": "2010-08-07", "status": "In Review", "upc": "885767757097", "url": "https://members.cdbaby.com/releases/hypercubes1/overview", "price_mur": 46.0, "live_status": "Pending"},
    {"id": "out_of_the_cube", "title": "Out of the cube", "artist": "The Hypercubes", "format": "Album", "release_date": "2009-01-01", "status": "Draft", "upc": "", "url": "https://members.cdbaby.com/releases/TheHypercubes1", "price_mur": 1150.0, "live_status": "Draft"},
    {"id": "retro_electro", "title": "Retro Electro", "artist": "Nicky C", "format": "Album (12 songs)", "release_date": "2008-08-08", "status": "Draft", "upc": "", "url": "https://members.cdbaby.com/releases/nickyc", "price_mur": 1150.0, "live_status": "Draft"},
    {"id": "in_between_the_lights", "title": "In between the lights", "artist": "The Hypercubes", "format": "Album", "release_date": "2008-05-05", "status": "Draft", "upc": "", "url": "https://members.cdbaby.com/releases/hypercubes3", "price_mur": 1150.0, "live_status": "Draft"},
    {"id": "technology", "title": "Technology", "artist": "Various Artists", "format": "Album", "release_date": "2008-08-08", "status": "Draft", "upc": "", "url": "https://members.cdbaby.com/releases/technology", "price_mur": 1150.0, "live_status": "Draft"},
    {"id": "genetics", "title": "Genetics", "artist": "Neo", "format": "Album", "release_date": "2003-03-03", "status": "Draft", "upc": "", "url": "https://members.cdbaby.com/releases/neo7", "price_mur": 1150.0, "live_status": "Draft"},
)


def ensure_music_table(conn: sqlite3.Connection) -> None:
    """Create music_releases table if missing and populate initial catalog when empty."""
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
        for r in SEED_RELEASES:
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


def list_releases_with_sales() -> list[dict[str, Any]]:
    """Return all music releases enriched with verified ledger sales metrics."""
    db_path = get_mau_db_path()
    releases: list[dict[str, Any]] = []
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        conn.row_factory = sqlite3.Row
        ensure_music_table(conn)
        rows = conn.execute("SELECT * FROM music_releases ORDER BY release_date DESC, title ASC").fetchall()
        for r in rows:
            item = dict(r)
            sales = _music_sales_metrics(conn, item["title"])
            item["sales_count"] = sales["sales_count"]
            item["revenue_mur"] = sales["revenue_mur"]
            releases.append(item)
    return releases


def list_releases_for_live_check(release_id: str = "") -> list[dict[str, Any]]:
    """Fetch music release id/title/url rows targeted for live URL probing."""
    db_path = get_mau_db_path()
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        conn.row_factory = sqlite3.Row
        ensure_music_table(conn)
        if release_id:
            rows = conn.execute("SELECT id, title, url FROM music_releases WHERE id = ?", (release_id,)).fetchall()
        else:
            rows = conn.execute("SELECT id, title, url FROM music_releases").fetchall()
        return [dict(r) for r in rows]


def update_release_live_statuses(updates: list[tuple[str, str]]) -> None:
    """Persist (live_status, id) updates in music_releases in one transaction."""
    if not updates:
        return
    db_path = get_mau_db_path()
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        ensure_music_table(conn)
        conn.executemany(
            "UPDATE music_releases SET live_status = ?, updated_at = datetime('now') WHERE id = ?",
            updates,
        )
        conn.commit()


def upsert_release(
    slug: str,
    title: str,
    artist: str,
    fmt: str,
    release_date: str,
    status: str,
    upc: str,
    url: str,
    price_mur: float,
) -> None:
    """Create or replace a music release in music_releases while preserving live_status."""
    db_path = get_mau_db_path()
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        ensure_music_table(conn)
        conn.execute(
            "INSERT OR REPLACE INTO music_releases (id, title, artist, format, release_date, status, upc, url, price_mur, live_status, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE((SELECT live_status FROM music_releases WHERE id = ?), 'Unchecked'), datetime('now'))",
            (slug, title, artist, fmt, release_date, status, upc, url, float(price_mur), slug),
        )
        conn.commit()


def delete_release(release_id: str) -> int:
    """Delete a music release from music_releases and return deleted row count."""
    db_path = get_mau_db_path()
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        ensure_music_table(conn)
        cur = conn.execute("DELETE FROM music_releases WHERE id = ?", (release_id,))
        conn.commit()
        return cur.rowcount
