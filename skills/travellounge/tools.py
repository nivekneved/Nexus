"""Skill: travellounge — Travel Lounge Ecosystem Bridge (Phase 1 Read + Phase 2 HITL Writes).

Pure Python stdlib (zero extra dependencies, zero raw Postgres/Supabase keys).
Routes all calls through Travel Lounge's HTTPS API so the 3-tier DB mirror
(Neon -> Supabase -> Prisma), 3-bucket media mirror, SQL identifier validation,
XSS sanitization, and ISR revalidation remain intact automatically.
"""

from __future__ import annotations

import json
import mimetypes
import os
import re
import sqlite3
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DB_PATH = ROOT_DIR / "local_ai" / "mau.db"
ENV_PATH = ROOT_DIR / ".env"

DEFAULT_PRIMARY_URL = "https://travellounge-2026-web.kevinadlib.workers.dev"
DEFAULT_FALLBACK_URL = "https://travellounge.mu"
ALLOWED_UPLOAD_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".pdf"}
MAX_UPLOAD_BYTES = 15 * 1024 * 1024
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
VALID_BOOKING_STATUSES = {"pending", "confirmed", "completed", "cancelled", "processing", "shipped"}


def _read_env_var(name: str, default: str = "") -> str:
    val = os.environ.get(name, "").strip()
    if val:
        return val
    if ENV_PATH.exists():
        try:
            for line in ENV_PATH.read_text(encoding="utf-8", errors="ignore").splitlines():
                m = re.match(rf"^{re.escape(name)}\s*=\s*(.*)$", line.strip())
                if m:
                    raw = m.group(1).strip()
                    if (raw.startswith('"') and raw.endswith('"')) or (raw.startswith("'") and raw.endswith("'")):
                        raw = raw[1:-1]
                    return raw.strip()
        except OSError:
            pass
    return default


def _api_bases() -> list[str]:
    primary = _read_env_var("TL_API_BASE_URL", DEFAULT_PRIMARY_URL).rstrip("/")
    fallback = _read_env_var("TL_FALLBACK_URL", DEFAULT_FALLBACK_URL).rstrip("/")
    return [primary] if primary == fallback else [primary, fallback]


def _auth_headers() -> dict[str, str]:
    headers: dict[str, str] = {}
    session_token = _read_env_var("TL_SESSION_TOKEN")
    api_secret = _read_env_var("TL_ADMIN_API_SECRET")
    if session_token:
        headers["Authorization"] = f"Bearer {session_token}"
    if api_secret:
        headers["x-admin-api-key"] = api_secret
    return headers


def _has_admin_auth() -> bool:
    return bool(_read_env_var("TL_SESSION_TOKEN") or _read_env_var("TL_ADMIN_API_SECRET"))


def _creator_override_enabled() -> bool:
    return _read_env_var("AIDEVEN_CREATOR_OVERRIDE", "false").lower() in {"1", "true", "yes"}


def _ensure_tables(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS tl_services_cache (
            id TEXT PRIMARY KEY,
            name TEXT,
            service_type TEXT,
            region TEXT,
            location TEXT,
            is_active INTEGER,
            image_url TEXT,
            short_description TEXT,
            updated_at TEXT,
            synced_at TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS tl_audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            actor TEXT NOT NULL,
            tool TEXT NOT NULL,
            target_id TEXT,
            payload_json TEXT,
            status TEXT NOT NULL,
            response_summary TEXT
        )
        """
    )
    conn.commit()


def _open_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    _ensure_tables(conn)
    return conn


def _log_audit(tool: str, target_id: str, payload: dict[str, Any], status: str, summary: str) -> None:
    try:
        conn = _open_db()
        try:
            conn.execute(
                """
                INSERT INTO tl_audit_log (created_at, actor, tool, target_id, payload_json, status, response_summary)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now(timezone.utc).isoformat(),
                    "aiDeven",
                    tool,
                    target_id,
                    json.dumps(payload, ensure_ascii=False)[:4000],
                    status,
                    str(summary)[:1000],
                ),
            )
            conn.commit()
        finally:
            conn.close()
    except sqlite3.Error:
        pass


def _hitl_gate(tool: str, target_id: str, preview: dict[str, Any], confirmed: bool) -> dict[str, Any] | None:
    if confirmed or _creator_override_enabled():
        if not _has_admin_auth():
            return {
                "ok": False,
                "status": "MISSING_CREDENTIALS",
                "error": "Set TL_ADMIN_API_SECRET or TL_SESSION_TOKEN in aiDeven/.env to run admin/write tools.",
            }
        return None
    _log_audit(tool, target_id, preview, "HITL_REQUIRED", "Awaiting creator confirmation")
    return {
        "ok": False,
        "status": "CONFIRMATION_REQUIRED",
        "tool": tool,
        "target_id": target_id,
        "preview": preview,
        "message": "HITL guardrail active. Re-call with confirmed=True (or set AIDEVEN_CREATOR_OVERRIDE=true) to execute.",
    }


def _db_query(payload: dict[str, Any], require_auth: bool = False, timeout: int = 20) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json", "User-Agent": "aiDeven-TravelLounge-Bridge/1.0"}
    if require_auth or _has_admin_auth():
        headers.update(_auth_headers())

    last_err = ""
    for base in _api_bases():
        url = f"{base}/api/db/query"
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                data["_endpoint"] = base
                return data
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")[:300]
            last_err = f"{url} -> HTTP {e.code}: {err_body}"
            if e.code in (400, 401, 403, 429):
                return {"data": None, "error": last_err, "_endpoint": base}
        except Exception as e:
            last_err = f"{url} -> {e}"
    return {"data": None, "error": last_err or "All Travel Lounge API endpoints unreachable."}


def _safe_booking_amount(row: dict[str, Any]) -> float:
    try:
        tp = float(row.get("total_price") or 0)
        if tp > 0:
            return tp
        return float(row.get("amount") or 0)
    except (TypeError, ValueError):
        return 0.0


# ---------------------------------------------------------------------------
# Phase 1 — Read, Telemetry & Local mau.db Cache Tools (Auto-Run)
# ---------------------------------------------------------------------------

def tl_health_check() -> dict[str, Any]:
    """Check health & latency across all Travel Lounge production and standby endpoints."""
    targets = [
        ("primary_web", "https://travellounge.mu"),
        ("cf_worker_standby", "https://travellounge-2026-web.kevinadlib.workers.dev"),
        ("cf_pages_admin", "https://travellounge-admin.pages.dev"),
        ("whatsapp_gateway", "https://whatsapp-flight-addon.onrender.com/ping"),
    ]
    results = []
    for name, url in targets:
        t0 = time.monotonic()
        try:
            req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "aiDeven-Health/1.0"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                code = resp.status
            results.append({"name": name, "url": url, "status": code, "ok": 200 <= code < 400, "ms": round((time.monotonic() - t0) * 1000)})
        except urllib.error.HTTPError as e:
            results.append({"name": name, "url": url, "status": e.code, "ok": False, "ms": round((time.monotonic() - t0) * 1000)})
        except Exception as e:
            results.append({"name": name, "url": url, "status": 0, "ok": False, "error": str(e), "ms": round((time.monotonic() - t0) * 1000)})

    db_res = _db_query({"table": "site_settings", "operation": "select", "selectCols": "key", "limitCount": 1}, timeout=12)
    db_ok = not db_res.get("error") and isinstance(db_res.get("data"), list)
    results.append({"name": "api_db_proxy", "endpoint": db_res.get("_endpoint"), "ok": db_ok, "error": db_res.get("error")})

    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "all_ok": all(r.get("ok") for r in results),
        "checks": results,
    }


def tl_sync_services_cache(limit: int = 500) -> dict[str, Any]:
    """Pull active Travel Lounge services into local mau.db mirror (tl_services_cache)."""
    cap = max(1, min(int(limit or 500), 1000))
    res = _db_query(
        {
            "table": "services",
            "operation": "select",
            "selectCols": "id, name, service_type, region, location, is_active, image_url, short_description, updated_at",
            "orderClause": 'ORDER BY "updated_at" DESC',
            "limitCount": cap,
        }
    )
    if res.get("error"):
        return {"ok": False, "error": res["error"]}

    rows = res.get("data") or []
    synced_at = datetime.now(timezone.utc).isoformat()
    conn = _open_db()
    try:
        for r in rows:
            conn.execute(
                """
                INSERT INTO tl_services_cache (id, name, service_type, region, location, is_active, image_url, short_description, updated_at, synced_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name,
                    service_type=excluded.service_type,
                    region=excluded.region,
                    location=excluded.location,
                    is_active=excluded.is_active,
                    image_url=excluded.image_url,
                    short_description=excluded.short_description,
                    updated_at=excluded.updated_at,
                    synced_at=excluded.synced_at
                """,
                (
                    str(r.get("id") or ""),
                    r.get("name"),
                    r.get("service_type"),
                    r.get("region"),
                    r.get("location"),
                    1 if r.get("is_active") else 0,
                    r.get("image_url"),
                    r.get("short_description"),
                    str(r.get("updated_at") or ""),
                    synced_at,
                ),
            )
        conn.commit()
    finally:
        conn.close()

    return {"ok": True, "synced_count": len(rows), "synced_at": synced_at, "source": res.get("_endpoint")}


def tl_search_services(query: str = "", service_type: str = "", limit: int = 20, force_live: bool = False) -> dict[str, Any]:
    """Search Travel Lounge services from local mau.db cache (0 cloud calls) with optional live sync."""
    cap = max(1, min(int(limit or 20), 100))
    conn = _open_db()
    try:
        count = conn.execute("SELECT COUNT(*) FROM tl_services_cache").fetchone()[0]
    finally:
        conn.close()

    if force_live or count == 0:
        sync_res = tl_sync_services_cache(limit=500)
        if not sync_res.get("ok") and count == 0:
            return {"ok": False, "error": sync_res.get("error")}

    sql = "SELECT id, name, service_type, region, location, is_active, image_url, updated_at, synced_at FROM tl_services_cache WHERE 1=1"
    params: list[Any] = []
    if query.strip():
        like = f"%{query.strip()}%"
        sql += " AND (name LIKE ? OR location LIKE ? OR region LIKE ?)"
        params.extend([like, like, like])
    if service_type.strip():
        sql += " AND LOWER(service_type) = LOWER(?)"
        params.append(service_type.strip())
    sql += " ORDER BY updated_at DESC LIMIT ?"
    params.append(cap)

    conn = _open_db()
    try:
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()

    return {"ok": True, "source": "local_mau_db", "count": len(rows), "services": rows}


def tl_get_site_settings(key: str = "") -> dict[str, Any]:
    """Read public site_settings entries from Travel Lounge."""
    payload: dict[str, Any] = {
        "table": "site_settings",
        "operation": "select",
        "selectCols": "key, value",
    }
    if key.strip():
        payload["conditions"] = [{"type": "eq", "col": "key", "val": key.strip()}]
    res = _db_query(payload)
    if res.get("error"):
        return {"ok": False, "error": res["error"]}
    return {"ok": True, "source": res.get("_endpoint"), "settings": res.get("data") or []}


def tl_get_local_audit_log(limit: int = 30) -> dict[str, Any]:
    """Return recent Travel Lounge actions logged by aiDeven in mau.db."""
    cap = max(1, min(int(limit or 30), 200))
    conn = _open_db()
    try:
        rows = [dict(r) for r in conn.execute("SELECT * FROM tl_audit_log ORDER BY id DESC LIMIT ?", (cap,)).fetchall()]
    finally:
        conn.close()
    return {"ok": True, "count": len(rows), "entries": rows}


# ---------------------------------------------------------------------------
# Phase 2 — Admin Read & HITL Write Tools
# ---------------------------------------------------------------------------

def tl_get_bookings(status: str = "", limit: int = 25) -> dict[str, Any]:
    """Fetch recent bookings (requires TL_ADMIN_API_SECRET or TL_SESSION_TOKEN in aiDeven/.env)."""
    if not _has_admin_auth():
        return {"ok": False, "error": "Set TL_ADMIN_API_SECRET or TL_SESSION_TOKEN in aiDeven/.env to read bookings."}
    cap = max(1, min(int(limit or 25), 100))
    conditions = []
    if status.strip():
        conditions.append({"type": "ilike", "col": "status", "val": status.strip()})
    res = _db_query(
        {
            "table": "bookings",
            "operation": "select",
            "selectCols": "id, booking_reference, customer_id, service_name, service_type, status, total_price, amount, check_in_date, created_at, customers(first_name, last_name, email)",
            "conditions": conditions,
            "orderClause": 'ORDER BY "created_at" DESC',
            "limitCount": cap,
        },
        require_auth=True,
    )
    if res.get("error"):
        return {"ok": False, "error": res["error"]}

    bookings = []
    for b in res.get("data") or []:
        cust = b.get("customers") or {}
        b_copy = dict(b)
        b_copy["effective_amount"] = _safe_booking_amount(b)
        b_copy["customer_name"] = f"{cust.get('first_name') or ''} {cust.get('last_name') or ''}".strip() or "Unknown Customer"
        bookings.append(b_copy)
    return {"ok": True, "source": res.get("_endpoint"), "count": len(bookings), "bookings": bookings}


def tl_get_inquiries(limit: int = 25) -> dict[str, Any]:
    """Fetch recent inquiries (requires TL_ADMIN_API_SECRET or TL_SESSION_TOKEN in aiDeven/.env)."""
    if not _has_admin_auth():
        return {"ok": False, "error": "Set TL_ADMIN_API_SECRET or TL_SESSION_TOKEN in aiDeven/.env to read inquiries."}
    cap = max(1, min(int(limit or 25), 100))
    res = _db_query(
        {
            "table": "inquiries",
            "operation": "select",
            "selectCols": "*",
            "orderClause": 'ORDER BY "created_at" DESC',
            "limitCount": cap,
        },
        require_auth=True,
    )
    if res.get("error"):
        return {"ok": False, "error": res["error"]}
    return {"ok": True, "source": res.get("_endpoint"), "count": len(res.get("data") or []), "inquiries": res.get("data") or []}


def tl_update_booking_status(booking_id: str, status: str, confirmed: bool = False) -> dict[str, Any]:
    """HITL Write: Update booking status (mirrors Neon -> Supabase + Prisma)."""
    bid = booking_id.strip()
    clean_status = status.strip()
    if not UUID_RE.match(bid):
        return {"ok": False, "error": "Invalid booking_id (must be a UUID)."}
    if clean_status.lower() not in VALID_BOOKING_STATUSES:
        return {"ok": False, "error": f"Invalid status '{clean_status}'. Allowed: {sorted(VALID_BOOKING_STATUSES)}"}

    preview = {"booking_id": bid, "status": clean_status}
    gate = _hitl_gate("tl_update_booking_status", bid, preview, confirmed)
    if gate:
        return gate

    res = _db_query(
        {
            "table": "bookings",
            "operation": "update",
            "mutateData": {"status": clean_status, "updated_at": datetime.now(timezone.utc).isoformat()},
            "conditions": [{"type": "eq", "col": "id", "val": bid}],
        },
        require_auth=True,
    )
    ok = not res.get("error")
    _log_audit("tl_update_booking_status", bid, preview, "OK" if ok else "ERROR", res.get("error") or "Updated")
    return {"ok": ok, "error": res.get("error"), "data": res.get("data"), "source": res.get("_endpoint")}


def tl_toggle_service_active(service_id: str, is_active: bool, confirmed: bool = False) -> dict[str, Any]:
    """HITL Write: Publish or pause a Travel Lounge service (auto-revalidates site cache)."""
    sid = service_id.strip()
    if not UUID_RE.match(sid):
        return {"ok": False, "error": "Invalid service_id (must be a UUID)."}

    preview = {"service_id": sid, "is_active": bool(is_active)}
    gate = _hitl_gate("tl_toggle_service_active", sid, preview, confirmed)
    if gate:
        return gate

    res = _db_query(
        {
            "table": "services",
            "operation": "update",
            "mutateData": {"is_active": bool(is_active), "updated_at": datetime.now(timezone.utc).isoformat()},
            "conditions": [{"type": "eq", "col": "id", "val": sid}],
        },
        require_auth=True,
    )
    ok = not res.get("error")
    _log_audit("tl_toggle_service_active", sid, preview, "OK" if ok else "ERROR", res.get("error") or "Updated")
    return {"ok": ok, "error": res.get("error"), "data": res.get("data"), "source": res.get("_endpoint")}


def tl_update_service_pricing(
    pricing_id: str,
    price: float | None = None,
    is_stop_sell: bool | None = None,
    confirmed: bool = False,
) -> dict[str, Any]:
    """HITL Write: Update price and/or stop-sell flag on a service_pricing row."""
    pid = pricing_id.strip()
    if not UUID_RE.match(pid):
        return {"ok": False, "error": "Invalid pricing_id (must be a UUID)."}

    updates: dict[str, Any] = {}
    if price is not None:
        if float(price) < 0:
            return {"ok": False, "error": "Price must be >= 0."}
        updates["price"] = float(price)
    if is_stop_sell is not None:
        updates["is_stop_sell"] = bool(is_stop_sell)
    if not updates:
        return {"ok": False, "error": "Provide at least one field: price or is_stop_sell."}

    preview = {"pricing_id": pid, "updates": updates}
    gate = _hitl_gate("tl_update_service_pricing", pid, preview, confirmed)
    if gate:
        return gate

    res = _db_query(
        {
            "table": "service_pricing",
            "operation": "update",
            "mutateData": updates,
            "conditions": [{"type": "eq", "col": "id", "val": pid}],
        },
        require_auth=True,
    )
    ok = not res.get("error")
    _log_audit("tl_update_service_pricing", pid, preview, "OK" if ok else "ERROR", res.get("error") or "Updated")
    return {"ok": ok, "error": res.get("error"), "data": res.get("data"), "source": res.get("_endpoint")}


def tl_upload_media(local_file_path: str, folder: str = "services", confirmed: bool = False) -> dict[str, Any]:
    """HITL Write: Upload a local image/PDF via /api/storage/upload (3-bucket mirror)."""
    file_path = Path(local_file_path).expanduser().resolve()
    if not file_path.exists() or not file_path.is_file():
        return {"ok": False, "error": f"File not found: {file_path}"}
    ext = file_path.suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXTS:
        return {"ok": False, "error": f"Unsupported file type '{ext}'. Allowed: {sorted(ALLOWED_UPLOAD_EXTS)}"}
    size = file_path.stat().st_size
    if size > MAX_UPLOAD_BYTES:
        return {"ok": False, "error": f"File exceeds 15 MB limit ({size} bytes)."}

    safe_folder = re.sub(r"[^a-zA-Z0-9_-]", "", folder.strip()) or "services"
    storage_key = f"{safe_folder}/{uuid.uuid4()}{ext}"
    preview = {"local_file": str(file_path), "storage_key": storage_key, "bytes": size}
    gate = _hitl_gate("tl_upload_media", storage_key, preview, confirmed)
    if gate:
        return gate

    mime = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
    boundary = f"----aiDeven{uuid.uuid4().hex}"
    file_bytes = file_path.read_bytes()

    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"path\"\r\n\r\n{storage_key}\r\n".encode("utf-8"),
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"bucket\"\r\n\r\nbucket\r\n".encode("utf-8"),
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{file_path.name}\"\r\nContent-Type: {mime}\r\n\r\n".encode("utf-8"),
        file_bytes,
        f"\r\n--{boundary}--\r\n".encode("utf-8"),
    ]
    body = b"".join(parts)

    headers = {
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "User-Agent": "aiDeven-TravelLounge-Bridge/1.0",
        **_auth_headers(),
    }

    last_err = ""
    for base in _api_bases():
        req = urllib.request.Request(f"{base}/api/storage/upload", data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                _log_audit("tl_upload_media", storage_key, preview, "OK", f"Uploaded via {base}")
                return {"ok": True, "source": base, "result": data.get("data")}
        except Exception as e:
            last_err = f"{base} -> {e}"

    _log_audit("tl_upload_media", storage_key, preview, "ERROR", last_err)
    return {"ok": False, "error": last_err}


def tl_upsert_editorial_post(
    title: str,
    slug: str,
    content_html: str,
    is_published: bool = False,
    post_id: str = "",
    confirmed: bool = False,
) -> dict[str, Any]:
    """HITL Write: Create or update an article/promo in editorial_posts (defaults to draft)."""
    clean_title = title.strip()
    clean_slug = re.sub(r"[^a-z0-9-]+", "-", slug.strip().lower()).strip("-")
    if not clean_title or not clean_slug:
        return {"ok": False, "error": "Both title and slug are required."}

    mutate: dict[str, Any] = {
        "title": clean_title,
        "slug": clean_slug,
        "content": content_html,
        "is_published": bool(is_published),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    if post_id.strip():
        if not UUID_RE.match(post_id.strip()):
            return {"ok": False, "error": "Invalid post_id (must be a UUID)."}
        op = "update"
        conditions = [{"type": "eq", "col": "id", "val": post_id.strip()}]
        target = post_id.strip()
    else:
        op = "upsert"
        conditions = []
        target = clean_slug

    preview = {"operation": op, "target": target, "title": clean_title, "slug": clean_slug, "is_published": bool(is_published)}
    gate = _hitl_gate("tl_upsert_editorial_post", target, preview, confirmed)
    if gate:
        return gate

    payload: dict[str, Any] = {
        "table": "editorial_posts",
        "operation": op,
        "mutateData": mutate,
        "conditions": conditions,
    }
    if op == "upsert":
        payload["onConflict"] = "slug"

    res = _db_query(payload, require_auth=True)
    ok = not res.get("error")
    _log_audit("tl_upsert_editorial_post", target, preview, "OK" if ok else "ERROR", res.get("error") or "Saved")
    return {"ok": ok, "error": res.get("error"), "data": res.get("data"), "source": res.get("_endpoint")}


TOOLS = {
    # Phase 1 — Read, Telemetry & Local Cache
    "tl_health_check": tl_health_check,
    "tl_sync_services_cache": tl_sync_services_cache,
    "tl_search_services": tl_search_services,
    "tl_get_site_settings": tl_get_site_settings,
    "tl_get_local_audit_log": tl_get_local_audit_log,
    # Phase 2 — Admin Read & HITL Writes
    "tl_get_bookings": tl_get_bookings,
    "tl_get_inquiries": tl_get_inquiries,
    "tl_update_booking_status": tl_update_booking_status,
    "tl_toggle_service_active": tl_toggle_service_active,
    "tl_update_service_pricing": tl_update_service_pricing,
    "tl_upload_media": tl_upload_media,
    "tl_upsert_editorial_post": tl_upsert_editorial_post,
}
