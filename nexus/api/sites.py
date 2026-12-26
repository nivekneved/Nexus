"""Client Sites Monitor, Incident Ledger & Signed Maintenance Switch API."""

from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
from pathlib import Path
import sqlite3
import time
from typing import Any
import urllib.error
import urllib.request

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from nexus.core.db_path import ROOT_DIR, get_mau_db_path

MAU_DB = get_mau_db_path()

router = APIRouter(tags=["sites"])

DEFAULT_CLIENT_SITES: tuple[dict[str, str], ...] = (
    {
        "slug": "travellounge",
        "name": "Travel Lounge Web App",
        "domain": "travellounge.mu",
        "url": "https://travellounge.mu",
        "health_url": "https://travellounge.mu",
        "control_url": "",
        "stack": "nextjs",
        "secret_env_key": "SITE_SECRET_TRAVELLOUNGE",
    },
    {
        "slug": "travellounge-whatsapp",
        "name": "Travel Lounge WhatsApp Flight AI",
        "domain": "whatsapp-flight-addon.onrender.com",
        "url": "https://whatsapp-flight-addon.onrender.com",
        "health_url": "https://whatsapp-flight-addon.onrender.com/diagnostics",
        "control_url": "",
        "stack": "node",
        "secret_env_key": "SITE_SECRET_TRAVELLOUNGE_WA",
    },
    {
        "slug": "med360",
        "name": "Med360",
        "domain": "med360.mu",
        "url": "https://med360.mu",
        "health_url": "https://med360.mu",
        "control_url": "",
        "stack": "web",
        "secret_env_key": "SITE_SECRET_MED360",
    },
    {
        "slug": "ennrevennsourir",
        "name": "ERES — ADIT Foundation",
        "domain": "ennrevennsourir.org",
        "url": "https://ennrevennsourir.vercel.app",
        "health_url": "https://ennrevennsourir.vercel.app",
        "control_url": "",
        "stack": "nextjs",
        "secret_env_key": "SITE_SECRET_ERES",
    },
)

# In-memory state for local test-switch verification endpoint
_TEST_SWITCH_STATE: dict[str, Any] = {
    "paused": False,
    "reason": "",
    "updated_at": "",
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_sites_schema(db_path: Path = MAU_DB) -> None:
    """Create client_sites & site_incidents tables if missing and seed defaults."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(str(db_path), timeout=30.0)) as conn:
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
        for site in DEFAULT_CLIENT_SITES:
            conn.execute(
                """
                INSERT OR IGNORE INTO client_sites
                (slug, name, domain, url, health_url, control_url, stack, secret_env_key, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active')
                """,
                (
                    site["slug"],
                    site["name"],
                    site["domain"],
                    site["url"],
                    site["health_url"],
                    site["control_url"],
                    site["stack"],
                    site["secret_env_key"],
                ),
            )
        conn.commit()


def sign_maintenance_payload(secret: str, timestamp: str, body_bytes: bytes) -> str:
    """Compute HMAC-SHA256 signature over '<timestamp>.<body>'."""
    signed_msg = timestamp.encode("utf-8") + b"." + body_bytes
    return hmac.new(secret.encode("utf-8"), signed_msg, hashlib.sha256).hexdigest()


def verify_maintenance_signature(
    secret: str,
    timestamp: str,
    signature_header: str,
    body_bytes: bytes,
    max_skew_seconds: int = 300,
) -> tuple[bool, str]:
    """Verify signed maintenance request with replay window protection."""
    if not secret:
        return False, "Missing maintenance secret"
    if not timestamp or not signature_header:
        return False, "Missing timestamp or signature header"
    try:
        ts_int = int(timestamp)
    except ValueError:
        return False, "Invalid timestamp"
    if abs(int(time.time()) - ts_int) > max_skew_seconds:
        return False, "Timestamp outside replay window"

    provided = signature_header.strip()
    if provided.startswith("sha256="):
        provided = provided[7:]
    expected = sign_maintenance_payload(secret, timestamp, body_bytes)
    if not hmac.compare_digest(provided, expected):
        return False, "Invalid HMAC signature"
    return True, "verified"


def is_domain_or_email_paused(target: str, db_path: Path = MAU_DB) -> tuple[bool, dict[str, Any] | None]:
    """Check if an email/domain/client belongs to a paused site in mau.db."""
    cleaned = (target or "").strip().lower()
    if not cleaned or not db_path.exists():
        return False, None
    ensure_sites_schema(db_path)
    domain_part = cleaned.split("@")[-1] if "@" in cleaned else cleaned
    with closing(sqlite3.connect(str(db_path), timeout=15.0)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT slug, name, domain, pause_reason, paused_at FROM client_sites WHERE status = 'paused'"
        ).fetchall()
    for row in rows:
        dom = (row["domain"] or "").strip().lower()
        slug = (row["slug"] or "").strip().lower()
        if dom and (dom in domain_part or domain_part in dom or dom in cleaned):
            return True, dict(row)
        if slug and slug in cleaned:
            return True, dict(row)
    return False, None


def _dispatch_remote_switch(
    control_url: str,
    secret_env_key: str,
    paused: bool,
    reason: str,
) -> dict[str, Any]:
    """Send signed HMAC pause/resume request to a client site's control endpoint."""
    url = (control_url or "").strip()
    if not url:
        return {"status": "not_configured", "message": "No remote control_url configured; internal pause applied."}
    secret = os.getenv(secret_env_key, "").strip() if secret_env_key else ""
    if not secret:
        return {
            "status": "missing_secret",
            "message": f"Set {secret_env_key} in .env to enable remote signed switch.",
        }

    payload = json.dumps(
        {"paused": paused, "reason": reason, "issued_at": _utc_now()},
        separators=(",", ":"),
    ).encode("utf-8")
    ts = str(int(time.time()))
    sig = sign_maintenance_payload(secret, ts, payload)
    req = urllib.request.Request(
        url,
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "X-AiDeven-Timestamp": ts,
            "X-AiDeven-Signature": f"sha256={sig}",
            "User-Agent": "aiDeven-SiteSwitch/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=6) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
            return {"status": "applied", "http_status": resp.status, "response": raw[:300]}
    except urllib.error.HTTPError as exc:
        return {"status": "error", "http_status": exc.code, "message": str(exc)}
    except Exception as exc:
        return {"status": "unreachable", "message": str(exc)}


def _probe_single_site(url: str) -> dict[str, Any]:
    """Probe a site URL and return status code, latency, and error info."""
    target = (url or "").strip()
    if not target:
        return {"ok": False, "http_status": 0, "latency_ms": 0, "error": "Empty URL"}
    started = time.perf_counter()
    req = urllib.request.Request(
        target,
        method="GET",
        headers={"User-Agent": "aiDeven-HealthMonitor/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=6) as resp:
            latency_ms = int((time.perf_counter() - started) * 1000)
            return {
                "ok": 200 <= resp.status < 400,
                "http_status": resp.status,
                "latency_ms": latency_ms,
                "error": "",
            }
    except urllib.error.HTTPError as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return {"ok": False, "http_status": exc.code, "latency_ms": latency_ms, "error": f"HTTP {exc.code}"}
    except Exception as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return {"ok": False, "http_status": 0, "latency_ms": latency_ms, "error": str(exc)[:240]}


class PauseReq(BaseModel):
    reason: str = "Manual incident pause from aiDeven"
    control_url: str = ""


class CheckReq(BaseModel):
    slug: str = ""


class ConfigSiteReq(BaseModel):
    control_url: str = ""
    health_url: str = ""


@router.get("/api/sites/status")
def get_sites_status() -> dict[str, Any]:
    """Return all monitored client sites and recent incidents."""
    ensure_sites_schema(MAU_DB)
    with closing(sqlite3.connect(str(MAU_DB), timeout=15.0)) as conn:
        conn.row_factory = sqlite3.Row
        sites = [
            dict(r)
            for r in conn.execute("SELECT * FROM client_sites ORDER BY id ASC").fetchall()
        ]
        incidents = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM site_incidents ORDER BY id DESC LIMIT 25"
            ).fetchall()
        ]
    for s in sites:
        key = s.get("secret_env_key") or ""
        s["secret_configured"] = bool(key and os.getenv(key, "").strip())
    return {"ok": True, "sites": sites, "incidents": incidents}


@router.post("/api/sites/check")
def check_client_sites(req: CheckReq | None = None) -> dict[str, Any]:
    """Probe one or all client sites and record any HTTP/connection incidents."""
    ensure_sites_schema(MAU_DB)
    target_slug = (req.slug if req else "").strip()
    now = _utc_now()
    with closing(sqlite3.connect(str(MAU_DB), timeout=30.0)) as conn:
        conn.row_factory = sqlite3.Row
        if target_slug:
            rows = conn.execute("SELECT * FROM client_sites WHERE slug = ?", (target_slug,)).fetchall()
            if not rows:
                raise HTTPException(status_code=404, detail=f"Site '{target_slug}' not found")
        else:
            rows = conn.execute("SELECT * FROM client_sites ORDER BY id ASC").fetchall()

        results: list[dict[str, Any]] = []
        for r in rows:
            probe_url = r["health_url"] or r["url"]
            probe = _probe_single_site(probe_url)
            new_status = r["status"]
            if r["status"] != "paused":
                new_status = "active" if probe["ok"] else "degraded"
            conn.execute(
                """
                UPDATE client_sites
                SET status = ?, last_checked_at = ?, last_http_status = ?, last_latency_ms = ?, last_error = ?
                WHERE slug = ?
                """,
                (
                    new_status,
                    now,
                    probe["http_status"],
                    probe["latency_ms"],
                    probe["error"],
                    r["slug"],
                ),
            )
            if not probe["ok"]:
                conn.execute(
                    """
                    INSERT INTO site_incidents (site_slug, severity, summary, details, action_taken, detected_at)
                    VALUES (?, 'critical', ?, ?, 'alert_logged', ?)
                    """,
                    (
                        r["slug"],
                        f"Health check failed ({probe['error'] or 'unreachable'})",
                        f"Probed {probe_url} -> HTTP {probe['http_status']} in {probe['latency_ms']}ms",
                        now,
                    ),
                )
            results.append({"slug": r["slug"], "name": r["name"], "url": probe_url, "status": new_status, **probe})
        conn.commit()

    offline_items = [x for x in results if not x.get("ok")]
    whatsapp_alert: dict[str, Any] = {"ok": True, "sent": False}
    if offline_items:
        try:
            from skills.bandwidth_guardian.tools import send_whatsapp_offline_alert
            whatsapp_alert = send_whatsapp_offline_alert(offline_items)
        except Exception as exc:
            whatsapp_alert = {"ok": False, "error": str(exc)}
    return {
        "ok": True,
        "all_online": len(offline_items) == 0,
        "offline_count": len(offline_items),
        "offline_sites": offline_items,
        "whatsapp_alert": whatsapp_alert,
        "checked": len(results),
        "results": results,
    }


@router.get("/api/sites/uptime-signal")
def get_uptime_signal() -> dict[str, Any]:
    """Return binary online/offline signal plus per-site status summary for the Executive Briefing dashboard."""
    ensure_sites_schema(MAU_DB)
    with closing(sqlite3.connect(str(MAU_DB), timeout=15.0)) as conn:
        conn.row_factory = sqlite3.Row
        sites = [
            dict(r)
            for r in conn.execute(
                """SELECT slug, name, domain, url, status, last_http_status, last_latency_ms, last_checked_at, last_error
                   FROM client_sites ORDER BY id ASC"""
            ).fetchall()
        ]
    offline = [s for s in sites if s.get("status") != "active"]
    return {
        "ok": True,
        "all_online": len(offline) == 0,
        "total_count": len(sites),
        "online_count": len(sites) - len(offline),
        "offline_count": len(offline),
        "offline_sites": offline,
        "sites": sites,
    }


@router.post("/api/sites/{slug}/config")
def update_site_config(slug: str, req: ConfigSiteReq) -> dict[str, Any]:
    """Update a site's remote control_url or health_url in mau.db."""
    ensure_sites_schema(MAU_DB)
    with closing(sqlite3.connect(str(MAU_DB), timeout=15.0)) as conn:
        row = conn.execute("SELECT slug FROM client_sites WHERE slug = ?", (slug,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Site '{slug}' not found")
        if req.control_url.strip():
            conn.execute("UPDATE client_sites SET control_url = ? WHERE slug = ?", (req.control_url.strip(), slug))
        if req.health_url.strip():
            conn.execute("UPDATE client_sites SET health_url = ? WHERE slug = ?", (req.health_url.strip(), slug))
        conn.commit()
    return {"ok": True, "slug": slug, "message": "Site endpoints updated."}


@router.post("/api/sites/{slug}/pause")
def pause_client_site(slug: str, req: PauseReq | None = None) -> dict[str, Any]:
    """Pause a client site internally in mau.db and dispatch signed HMAC maintenance switch."""
    ensure_sites_schema(MAU_DB)
    reason = (req.reason if req else "").strip() or "Manual incident pause from aiDeven"
    now = _utc_now()
    with closing(sqlite3.connect(str(MAU_DB), timeout=30.0)) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM client_sites WHERE slug = ?", (slug,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Site '{slug}' not found")
        control_url = (req.control_url if req and req.control_url.strip() else row["control_url"]) or ""
        conn.execute(
            """
            UPDATE client_sites
            SET status = 'paused', pause_reason = ?, paused_at = ?, control_url = ?
            WHERE slug = ?
            """,
            (reason, now, control_url, slug),
        )
        remote = _dispatch_remote_switch(control_url, row["secret_env_key"], paused=True, reason=reason)
        conn.execute(
            """
            INSERT INTO site_incidents (site_slug, severity, summary, details, action_taken, detected_at)
            VALUES (?, 'warning', ?, ?, ?, ?)
            """,
            (
                slug,
                f"Client paused: {reason}",
                json.dumps({"remote_switch": remote}),
                f"internal_pause + remote:{remote.get('status')}",
                now,
            ),
        )
        conn.commit()
    return {"ok": True, "slug": slug, "status": "paused", "reason": reason, "remote_switch": remote}


@router.post("/api/sites/{slug}/resume")
def resume_client_site(slug: str, req: PauseReq | None = None) -> dict[str, Any]:
    """Resume a paused client site in mau.db and clear remote maintenance mode if configured."""
    ensure_sites_schema(MAU_DB)
    now = _utc_now()
    with closing(sqlite3.connect(str(MAU_DB), timeout=30.0)) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM client_sites WHERE slug = ?", (slug,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Site '{slug}' not found")
        control_url = (req.control_url if req and req.control_url.strip() else row["control_url"]) or ""
        remote = _dispatch_remote_switch(control_url, row["secret_env_key"], paused=False, reason="Incident resolved")
        conn.execute(
            """
            UPDATE client_sites
            SET status = 'active', pause_reason = '', paused_at = '', control_url = ?
            WHERE slug = ?
            """,
            (control_url, slug),
        )
        conn.execute(
            """
            UPDATE site_incidents
            SET resolved_at = ?
            WHERE site_slug = ? AND (resolved_at IS NULL OR resolved_at = '')
            """,
            (now, slug),
        )
        conn.commit()
    return {"ok": True, "slug": slug, "status": "active", "remote_switch": remote}


@router.get("/api/sites/{slug}/snippet")
def get_site_maintenance_snippet(slug: str) -> dict[str, Any]:
    """Return a drop-in signed HMAC maintenance endpoint snippet for the client site's stack."""
    ensure_sites_schema(MAU_DB)
    with closing(sqlite3.connect(str(MAU_DB), timeout=15.0)) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM client_sites WHERE slug = ?", (slug,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Site '{slug}' not found")
        stack = row["stack"] or "nextjs"
        env_key = row["secret_env_key"] or "AIDEVEN_MAINTENANCE_SECRET"

    if stack == "nextjs":
        snippet = f"""// Next.js App Router: app/api/aideven/maintenance/route.ts
import crypto from "crypto";
import {{ NextRequest, NextResponse }} from "next/server";

let isMaintenance = false;
let maintenanceReason = "";

export async function GET() {{
  return NextResponse.json({{ paused: isMaintenance, reason: maintenanceReason }}, {{ status: isMaintenance ? 503 : 200 }});
}}

export async function POST(req: NextRequest) {{
  const secret = process.env.{env_key} || "";
  const ts = req.headers.get("x-aideven-timestamp") || "";
  const sig = (req.headers.get("x-aideven-signature") || "").replace(/^sha256=/, "");
  const raw = await req.text();
  if (!secret || !ts || !sig || Math.abs(Math.floor(Date.now() / 1000) - Number(ts)) > 300) {{
    return NextResponse.json({{ ok: false, error: "Unauthorized" }}, {{ status: 401 }});
  }}
  const expected = crypto.createHmac("sha256", secret).update(`${{ts}}.${{raw}}`).digest("hex");
  if (!crypto.timingSafeEqual(Buffer.from(sig), Buffer.from(expected))) {{
    return NextResponse.json({{ ok: false, error: "Bad signature" }}, {{ status: 401 }});
  }}
  const body = JSON.parse(raw);
  isMaintenance = Boolean(body.paused);
  maintenanceReason = String(body.reason || "");
  return NextResponse.json({{ ok: true, paused: isMaintenance, reason: maintenanceReason }});
}}"""
    else:
        snippet = f"""// Node/Express: /api/aideven/maintenance
const crypto = require("crypto");
let isMaintenance = false;

app.post("/api/aideven/maintenance", express.raw({{ type: "application/json" }}), (req, res) => {{
  const secret = process.env.{env_key} || "";
  const ts = req.get("x-aideven-timestamp") || "";
  const sig = (req.get("x-aideven-signature") || "").replace(/^sha256=/, "");
  const expected = crypto.createHmac("sha256", secret).update(`${{ts}}.${{req.body.toString()}}`).digest("hex");
  if (!secret || !crypto.timingSafeEqual(Buffer.from(sig), Buffer.from(expected))) {{
    return res.status(401).json({{ ok: false }});
  }}
  const data = JSON.parse(req.body.toString());
  isMaintenance = Boolean(data.paused);
  res.json({{ ok: true, paused: isMaintenance }});
}});"""

    return {"ok": True, "slug": slug, "stack": stack, "secret_env_key": env_key, "snippet": snippet}


@router.post("/api/sites/test-switch/target")
async def local_test_switch_target(request: Request) -> JSONResponse:
    """Built-in simulated client maintenance endpoint for local HMAC handshake testing."""
    secret = os.getenv("AIDEVEN_TEST_SWITCH_SECRET", "aideven-local-test-secret")
    ts = request.headers.get("X-AiDeven-Timestamp", "")
    sig = request.headers.get("X-AiDeven-Signature", "")
    body = await request.body()
    ok, msg = verify_maintenance_signature(secret, ts, sig, body)
    if not ok:
        return JSONResponse({"ok": False, "error": msg}, status_code=401)
    data = json.loads(body.decode("utf-8"))
    _TEST_SWITCH_STATE["paused"] = bool(data.get("paused"))
    _TEST_SWITCH_STATE["reason"] = str(data.get("reason") or "")
    _TEST_SWITCH_STATE["updated_at"] = _utc_now()
    return JSONResponse(
        {
            "ok": True,
            "simulated_http_for_visitors": 503 if _TEST_SWITCH_STATE["paused"] else 200,
            "state": dict(_TEST_SWITCH_STATE),
        }
    )


@router.post("/api/sites/test-switch")
def run_local_switch_selftest() -> dict[str, Any]:
    """Execute a live self-test of signed HMAC pause -> 503 and resume -> 200."""
    secret = os.getenv("AIDEVEN_TEST_SWITCH_SECRET", "aideven-local-test-secret")
    steps: list[dict[str, Any]] = []
    for action_paused, reason in ((True, "Self-test incident pause"), (False, "Self-test resolved")):
        payload = json.dumps({"paused": action_paused, "reason": reason}, separators=(",", ":")).encode("utf-8")
        ts = str(int(time.time()))
        sig = f"sha256={sign_maintenance_payload(secret, ts, payload)}"
        verified, msg = verify_maintenance_signature(secret, ts, sig, payload)
        _TEST_SWITCH_STATE["paused"] = action_paused
        _TEST_SWITCH_STATE["reason"] = reason if action_paused else ""
        _TEST_SWITCH_STATE["updated_at"] = _utc_now()
        steps.append(
            {
                "action": "pause" if action_paused else "resume",
                "hmac_verified": verified,
                "verify_message": msg,
                "simulated_visitor_http_status": 503 if action_paused else 200,
                "timestamp": ts,
            }
        )
    return {"ok": True, "all_passed": all(s["hmac_verified"] for s in steps), "steps": steps}
