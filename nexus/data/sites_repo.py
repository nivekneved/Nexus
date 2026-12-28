"""Repository for client_sites & site_incidents tables (data access only)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from nexus.core.db_path import get_mau_db_path
from nexus.data.db import execute_write, fetch_all, fetch_one, get_connection

MAU_DB = get_mau_db_path()


def ensure_sites_schema(default_sites: tuple[dict[str, str], ...], db_path: Path = MAU_DB) -> None:
    """Create client_sites & site_incidents tables if missing and seed defaults."""
    with get_connection(db_path=db_path, row_factory=False) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS client_sites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                domain TEXT NOT NULL,
                url TEXT NOT NULL,
                health_url TEXT DEFAULT '',
                control_url TEXT DEFAULT '',
                stack TEXT DEFAULT 'nextjs',
                secret_env_key TEXT DEFAULT '',
                status TEXT DEFAULT 'active',
                pause_reason TEXT DEFAULT '',
                paused_at TEXT DEFAULT '',
                last_checked_at TEXT DEFAULT '',
                last_http_status INTEGER DEFAULT 0,
                last_latency_ms INTEGER DEFAULT 0,
                last_error TEXT DEFAULT ''
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS site_incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                site_slug TEXT NOT NULL,
                severity TEXT DEFAULT 'info',
                summary TEXT NOT NULL,
                details TEXT DEFAULT '',
                action_taken TEXT DEFAULT '',
                detected_at TEXT NOT NULL,
                resolved_at TEXT DEFAULT ''
            )
            """
        )
        for site in default_sites:
            conn.execute(
                """
                INSERT OR IGNORE INTO client_sites
                (slug, name, domain, url, health_url, control_url, stack, secret_env_key, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active')
                """,
                (
                    site["slug"], site["name"], site["domain"], site["url"],
                    site["health_url"], site["control_url"], site["stack"], site["secret_env_key"],
                ),
            )
        conn.commit()


def list_paused_sites(db_path: Path = MAU_DB) -> list[dict[str, Any]]:
    return fetch_all(
        "SELECT slug, name, domain, pause_reason, paused_at FROM client_sites WHERE status = 'paused'",
        db_path=db_path,
    )


def list_all_sites(db_path: Path = MAU_DB) -> list[dict[str, Any]]:
    return fetch_all("SELECT * FROM client_sites ORDER BY id ASC", db_path=db_path)


def list_uptime_sites(db_path: Path = MAU_DB) -> list[dict[str, Any]]:
    return fetch_all(
        """SELECT slug, name, domain, url, status, last_http_status, last_latency_ms, last_checked_at, last_error
           FROM client_sites ORDER BY id ASC""",
        db_path=db_path,
    )


def list_recent_incidents(limit: int = 25, db_path: Path = MAU_DB) -> list[dict[str, Any]]:
    return fetch_all("SELECT * FROM site_incidents ORDER BY id DESC LIMIT ?", (int(limit),), db_path=db_path)


def get_site_by_slug(slug: str, db_path: Path = MAU_DB) -> dict[str, Any] | None:
    return fetch_one("SELECT * FROM client_sites WHERE slug = ?", (slug,), db_path=db_path)


def update_site_probe_result(
    slug: str,
    *,
    status: str,
    checked_at: str,
    http_status: int,
    latency_ms: int,
    error: str,
    db_path: Path = MAU_DB,
) -> None:
    execute_write(
        """
        UPDATE client_sites
        SET status = ?, last_checked_at = ?, last_http_status = ?, last_latency_ms = ?, last_error = ?
        WHERE slug = ?
        """,
        (status, checked_at, http_status, latency_ms, error, slug),
        db_path=db_path,
    )


def insert_site_incident(
    slug: str,
    *,
    severity: str,
    summary: str,
    details: str,
    action_taken: str,
    detected_at: str,
    db_path: Path = MAU_DB,
) -> None:
    execute_write(
        """
        INSERT INTO site_incidents (site_slug, severity, summary, details, action_taken, detected_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (slug, severity, summary, details, action_taken, detected_at),
        db_path=db_path,
    )


def update_site_endpoints(slug: str, *, control_url: str = "", health_url: str = "", db_path: Path = MAU_DB) -> None:
    if control_url:
        execute_write("UPDATE client_sites SET control_url = ? WHERE slug = ?", (control_url, slug), db_path=db_path)
    if health_url:
        execute_write("UPDATE client_sites SET health_url = ? WHERE slug = ?", (health_url, slug), db_path=db_path)


def set_site_paused(slug: str, *, reason: str, paused_at: str, control_url: str, db_path: Path = MAU_DB) -> None:
    execute_write(
        """
        UPDATE client_sites
        SET status = 'paused', pause_reason = ?, paused_at = ?, control_url = ?
        WHERE slug = ?
        """,
        (reason, paused_at, control_url, slug),
        db_path=db_path,
    )


def set_site_active(slug: str, *, control_url: str, resolved_at: str, db_path: Path = MAU_DB) -> None:
    execute_write(
        """
        UPDATE client_sites
        SET status = 'active', pause_reason = '', paused_at = '', control_url = ?
        WHERE slug = ?
        """,
        (control_url, slug),
        db_path=db_path,
    )
    execute_write(
        """
        UPDATE site_incidents
        SET resolved_at = ?
        WHERE site_slug = ? AND (resolved_at IS NULL OR resolved_at = '')
        """,
        (resolved_at, slug),
        db_path=db_path,
    )
