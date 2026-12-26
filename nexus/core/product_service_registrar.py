"""
AI Product & Service Registrar for aiDeven.
Single Source of Truth: all product/service business data lives in local_ai/mau.db
(`products_catalog` + `deal_room_offers`) — zero duplicate JSON files.
"""

from __future__ import annotations

from contextlib import closing
import sqlite3
import time
from pathlib import Path
from typing import Any

from nexus.core.db_path import ROOT_DIR, get_mau_db_path
from skills.revenue_engine.tools import generate_landing_page

DEAL_DB = get_mau_db_path()


def _ensure_products_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS products_catalog (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            type TEXT NOT NULL DEFAULT 'product',
            domain TEXT NOT NULL DEFAULT '',
            client TEXT NOT NULL DEFAULT '',
            tech_stack TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Online',
            setup_fee_mur REAL NOT NULL DEFAULT 0,
            retainer_mur REAL NOT NULL DEFAULT 0,
            buyout_mur REAL NOT NULL DEFAULT 0,
            pitch_en TEXT NOT NULL DEFAULT '',
            pitch_fr TEXT NOT NULL DEFAULT '',
            gumroad_url TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL
        )
        """
    )


def list_registered_products() -> list[dict[str, Any]]:
    """List all registered products and active SaaS assets straight from mau.db."""
    if not DEAL_DB.exists():
        return []
    with closing(sqlite3.connect(str(DEAL_DB))) as conn:
        conn.row_factory = sqlite3.Row
        _ensure_products_table(conn)
        rows = conn.execute(
            """SELECT * FROM products_catalog
               ORDER BY CASE
                   WHEN id = 'ennrevennsourir' THEN 1
                   WHEN id = 'travellounge' THEN 2
                   WHEN id = 'whatsapp_flight_enquiry_booking' THEN 3
                   WHEN id = 'med360' THEN 4
                   WHEN LOWER(COALESCE(type, '')) LIKE '%web app%' THEN 5
                   ELSE 10
               END, rowid ASC"""
        ).fetchall()
        return [dict(r) for r in rows]


def register_product_service_ai(
    product_name: str,
    domain: str = "",
    tech_stack: str = "React · Supabase · Vercel",
    price_mur: float = 35000.0,
    description: str = "",
    gumroad_url: str = "",
) -> dict[str, Any]:
    """Register a new product/service directly into mau.db (single source of truth)."""
    safe_name = product_name.strip()
    slug = safe_name.lower().replace(" ", "_").replace("-", "_")
    clean_dom = domain.strip().lower().replace("https://", "").replace("http://", "")
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")
    pitch_en = description or f"Turnkey deployment of {safe_name}. 14-day setup, 100% source code ownership from Day 1."
    pitch_fr = f"Déploiement clé en main de {safe_name}. Configuration sous 14 jours, pleine propriété du code."

    with closing(sqlite3.connect(str(DEAL_DB))) as conn:
        _ensure_products_table(conn)
        conn.execute(
            """
            INSERT INTO products_catalog
                (id, name, type, domain, client, tech_stack, status, setup_fee_mur, retainer_mur, buyout_mur, pitch_en, pitch_fr, gumroad_url, updated_at)
            VALUES (?, ?, 'saas_product', ?, 'General Prospect', ?, 'Online', ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name=excluded.name,
                domain=excluded.domain,
                tech_stack=excluded.tech_stack,
                setup_fee_mur=excluded.setup_fee_mur,
                retainer_mur=excluded.retainer_mur,
                buyout_mur=excluded.buyout_mur,
                pitch_en=excluded.pitch_en,
                pitch_fr=excluded.pitch_fr,
                gumroad_url=excluded.gumroad_url,
                updated_at=excluded.updated_at
            """,
            (
                slug,
                safe_name,
                clean_dom or f"{slug}.vercel.app",
                tech_stack,
                price_mur,
                round(price_mur * 0.3),
                round(price_mur * 4.0),
                pitch_en,
                pitch_fr,
                gumroad_url,
                now_str,
            ),
        )

        row = conn.execute("SELECT id FROM deal_room_offers WHERE asset_name = ?;", (safe_name,)).fetchone()
        if row:
            conn.execute(
                """UPDATE deal_room_offers SET setup_fee_mur = ?, retainer_mur = ?, pitch_en = ?, pitch_fr = ?, updated_at = ? WHERE id = ?;""",
                (price_mur, round(price_mur * 0.3), pitch_en, pitch_fr, now_str, row[0]),
            )
        else:
            conn.execute(
                """INSERT INTO deal_room_offers (asset_name, client_name, vertical, setup_fee_mur, retainer_mur, buyout_mur, pitch_en, pitch_fr, demo_script, created_at, updated_at)
                   VALUES (?, 'General Prospect', 'ai_registered_product', ?, ?, ?, ?, ?, '', ?, ?);""",
                (safe_name, price_mur, round(price_mur * 0.3), round(price_mur * 4.0), pitch_en, pitch_fr, now_str, now_str),
            )
        conn.commit()
        total = conn.execute("SELECT COUNT(*) FROM products_catalog").fetchone()[0]

    lp_res = generate_landing_page(
        offer_name=safe_name,
        price_mur=price_mur,
        value_proposition=pitch_en,
        target_audience="Mauritius Enterprises & Regional SMEs",
    )

    return {
        "ok": True,
        "product_name": safe_name,
        "product_id": slug,
        "domain": clean_dom or f"{slug}.vercel.app",
        "landing_page_html": lp_res.get("file_path"),
        "total_registered_products": total,
        "message": f"Registered '{safe_name}' in mau.db (single source of truth).",
    }
