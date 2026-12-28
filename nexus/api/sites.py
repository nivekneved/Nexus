"""Client Sites Monitor, Incident Ledger & Signed Maintenance Switch API."""

from __future__ import annotations

import json
import os
import time
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from nexus.data import sites_repo
from nexus.api.sites_helpers import (
    DEFAULT_CLIENT_SITES,
    MAU_DB,
    _TEST_SWITCH_STATE,
    _check_and_persist_site,
    _dispatch_remote_switch,
    _notify_offline_sites,
    _probe_dns_records,
    _probe_single_site,
    _probe_smtp_ports,
    _send_diagnostic_email,
    _utc_now,
    build_site_maintenance_snippet,
    ensure_sites_schema,
    is_domain_or_email_paused,
    sign_maintenance_payload,
    verify_maintenance_signature,
)

router = APIRouter(tags=["sites"])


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
    sites = sites_repo.list_all_sites(db_path=MAU_DB)
    incidents = sites_repo.list_recent_incidents(limit=25, db_path=MAU_DB)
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
    if target_slug:
        row = sites_repo.get_site_by_slug(target_slug, db_path=MAU_DB)
        if not row:
            raise HTTPException(status_code=404, detail=f"Site '{target_slug}' not found")
        rows = [row]
    else:
        rows = sites_repo.list_all_sites(db_path=MAU_DB)
    results = [_check_and_persist_site(r, now, db_path=MAU_DB) for r in rows]

    offline_items = [x for x in results if not x.get("ok")]
    return {
        "ok": True,
        "all_online": len(offline_items) == 0,
        "offline_count": len(offline_items),
        "offline_sites": offline_items,
        "whatsapp_alert": _notify_offline_sites(offline_items),
        "checked": len(results),
        "results": results,
    }


@router.get("/api/sites/uptime-signal")
def get_uptime_signal() -> dict[str, Any]:
    """Return binary online/offline signal plus per-site status summary for the Executive Briefing dashboard."""
    ensure_sites_schema(MAU_DB)
    sites = sites_repo.list_uptime_sites(db_path=MAU_DB)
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
    if not sites_repo.get_site_by_slug(slug, db_path=MAU_DB):
        raise HTTPException(status_code=404, detail=f"Site '{slug}' not found")
    sites_repo.update_site_endpoints(slug, control_url=req.control_url.strip(), health_url=req.health_url.strip(), db_path=MAU_DB)
    return {"ok": True, "slug": slug, "message": "Site endpoints updated."}


@router.post("/api/sites/{slug}/pause")
def pause_client_site(slug: str, req: PauseReq | None = None) -> dict[str, Any]:
    """Pause a client site internally in mau.db and dispatch signed HMAC maintenance switch."""
    ensure_sites_schema(MAU_DB)
    reason = (req.reason if req else "").strip() or "Manual incident pause from aiDeven"
    now = _utc_now()
    row = sites_repo.get_site_by_slug(slug, db_path=MAU_DB)
    if not row:
        raise HTTPException(status_code=404, detail=f"Site '{slug}' not found")
    control_url = (req.control_url if req and req.control_url.strip() else row["control_url"]) or ""
    sites_repo.set_site_paused(slug, reason=reason, paused_at=now, control_url=control_url, db_path=MAU_DB)
    remote = _dispatch_remote_switch(control_url, row["secret_env_key"], paused=True, reason=reason)
    sites_repo.insert_site_incident(
        slug,
        severity="warning",
        summary=f"Client paused: {reason}",
        details=json.dumps({"remote_switch": remote}),
        action_taken=f"internal_pause + remote:{remote.get('status')}",
        detected_at=now,
        db_path=MAU_DB,
    )
    return {"ok": True, "slug": slug, "status": "paused", "reason": reason, "remote_switch": remote}


@router.post("/api/sites/{slug}/resume")
def resume_client_site(slug: str, req: PauseReq | None = None) -> dict[str, Any]:
    """Resume a paused client site in mau.db and clear remote maintenance mode if configured."""
    ensure_sites_schema(MAU_DB)
    now = _utc_now()
    row = sites_repo.get_site_by_slug(slug, db_path=MAU_DB)
    if not row:
        raise HTTPException(status_code=404, detail=f"Site '{slug}' not found")
    control_url = (req.control_url if req and req.control_url.strip() else row["control_url"]) or ""
    remote = _dispatch_remote_switch(control_url, row["secret_env_key"], paused=False, reason="Incident resolved")
    sites_repo.set_site_active(slug, control_url=control_url, resolved_at=now, db_path=MAU_DB)
    return {"ok": True, "slug": slug, "status": "active", "remote_switch": remote}


class TestEmailReq(BaseModel):
    send_test: bool = False
    to_email: str = ""


@router.post("/api/sites/{slug}/test-email")
def test_site_email_health(slug: str, req: TestEmailReq | None = None) -> dict[str, Any]:
    """Run live DNS MX/SPF/DMARC + SMTP port probe for a client site domain, with optional test send."""
    ensure_sites_schema(MAU_DB)
    row = sites_repo.get_site_by_slug(slug, db_path=MAU_DB)
    if not row:
        raise HTTPException(status_code=404, detail=f"Site '{slug}' not found")
    domain = (row["domain"] or "").strip()
    site_name = row["name"] or slug

    if not domain or "." not in domain:
        return {"ok": False, "slug": slug, "domain": domain, "error": "No valid domain configured for this site."}

    mxs, mx_error, spf, dmarc = _probe_dns_records(domain)
    smtp_probe = _probe_smtp_ports(mxs)
    test_email_result = (
        _send_diagnostic_email(site_name, domain, req.to_email, mxs, mx_error, spf, dmarc)
        if req and req.send_test
        else None
    )
    return {
        "ok": True,
        "slug": slug,
        "site_name": site_name,
        "domain": domain,
        "mx_ok": len(mxs) > 0,
        "mx_records": mxs,
        "mx_error": mx_error,
        "spf": spf,
        "dmarc": dmarc,
        "smtp_probe": smtp_probe,
        "test_email": test_email_result,
    }


@router.get("/api/sites/{slug}/snippet")
def get_site_maintenance_snippet(slug: str) -> dict[str, Any]:
    """Return a drop-in signed HMAC maintenance endpoint snippet for the client site's stack."""
    ensure_sites_schema(MAU_DB)
    row = sites_repo.get_site_by_slug(slug, db_path=MAU_DB)
    if not row:
        raise HTTPException(status_code=404, detail=f"Site '{slug}' not found")
    stack = row["stack"] or "nextjs"
    env_key = row["secret_env_key"] or "AIDEVEN_MAINTENANCE_SECRET"

    snippet = build_site_maintenance_snippet(stack, env_key)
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
