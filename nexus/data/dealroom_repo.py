"""Repository for Commercial Deal Room offers (data access only)."""

from __future__ import annotations

from typing import Any

from nexus.data.db import execute_write, fetch_all


def ensure_dealroom_table() -> None:
    """Create deal_room_offers table if it does not exist."""
    execute_write(
        """
        CREATE TABLE IF NOT EXISTS deal_room_offers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_name TEXT NOT NULL,
            client_name TEXT NOT NULL DEFAULT 'Enterprise Client',
            vertical TEXT NOT NULL DEFAULT 'travel_dmc',
            setup_fee_mur INTEGER NOT NULL DEFAULT 85000,
            retainer_mur INTEGER NOT NULL DEFAULT 25000,
            buyout_mur INTEGER NOT NULL DEFAULT 2500000,
            pitch_en TEXT NOT NULL DEFAULT '',
            pitch_fr TEXT NOT NULL DEFAULT '',
            demo_script TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """
    )


def list_dealroom_offers() -> list[dict[str, Any]]:
    """Return all Commercial Deal Room offers ordered newest first."""
    ensure_dealroom_table()
    return fetch_all("SELECT * FROM deal_room_offers ORDER BY id DESC;")


def save_dealroom_offer(
    *,
    offer_id: int,
    asset_name: str,
    client_name: str,
    vertical: str,
    setup_fee_mur: int,
    retainer_mur: int,
    buyout_mur: int,
    pitch_en: str,
    pitch_fr: str,
    demo_script: str,
    timestamp: str,
) -> int:
    """Insert or update a Commercial Deal Room offer and return its ID."""
    ensure_dealroom_table()
    if offer_id > 0:
        execute_write(
            """
            UPDATE deal_room_offers SET
                asset_name = ?, client_name = ?, vertical = ?,
                setup_fee_mur = ?, retainer_mur = ?, buyout_mur = ?,
                pitch_en = ?, pitch_fr = ?, demo_script = ?, updated_at = ?
            WHERE id = ?;
            """,
            (
                asset_name, client_name, vertical,
                setup_fee_mur, retainer_mur, buyout_mur,
                pitch_en, pitch_fr, demo_script, timestamp, offer_id,
            ),
        )
        return offer_id
    return execute_write(
        """
        INSERT INTO deal_room_offers (
            asset_name, client_name, vertical, setup_fee_mur, retainer_mur,
            buyout_mur, pitch_en, pitch_fr, demo_script, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            asset_name, client_name, vertical, setup_fee_mur, retainer_mur,
            buyout_mur, pitch_en, pitch_fr, demo_script, timestamp, timestamp,
        ),
    )


def delete_dealroom_offer(offer_id: int) -> None:
    """Delete a Commercial Deal Room offer by ID."""
    ensure_dealroom_table()
    execute_write("DELETE FROM deal_room_offers WHERE id = ?;", (int(offer_id),))
