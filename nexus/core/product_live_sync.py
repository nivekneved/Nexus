"""Live Product & Site Diagnostics using configured .env integration keys (zero secret leakage)."""

from __future__ import annotations

from datetime import datetime, timezone
import os
import socket
import ssl
from typing import Any

from nexus.api.sites_helpers import _probe_dns_records, _probe_single_site
from nexus.core.http_pool import http_get, http_post
from nexus.data import crm_repo, sites_repo


def _check_ssl_expiry(domain: str) -> dict[str, Any]:
    """Check TLS certificate expiry days for a domain."""
    host = (domain or "").strip().lower().split("/")[0].split(":")[0]
    if not host or "." not in host:
        return {"ok": False, "days_left": None, "error": "No domain"}
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, 443), timeout=5) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                cert = ssock.getpeercert()
        not_after = cert.get("notAfter", "")
        exp = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        days_left = (exp - datetime.now(timezone.utc)).days
        return {"ok": days_left > 7, "days_left": days_left, "error": ""}
    except Exception as exc:
        return {"ok": False, "days_left": None, "error": str(exc)[:120]}


def _probe_gumroad_live() -> dict[str, Any]:
    """Fetch live product & sales summary from Gumroad if GUMROAD_ACCESS_TOKEN is set."""
    token = os.getenv("GUMROAD_ACCESS_TOKEN", "").strip()
    if not token:
        return {"configured": False, "ok": False, "products": []}
    try:
        r = http_get("https://api.gumroad.com/v2/products", params={"access_token": token}, timeout=8.0)
        data = r.json() if r.status_code == 200 else {}
        prods = data.get("products") or []
        return {
            "configured": True,
            "ok": bool(data.get("success")),
            "count": len(prods),
            "products": [
                {
                    "name": p.get("name"),
                    "published": bool(p.get("published")),
                    "sales_count": int(p.get("sales_count") or 0),
                    "sales_usd_cents": int(p.get("sales_usd_cents") or 0),
                    "short_url": p.get("short_url") or "",
                }
                for p in prods
            ],
        }
    except Exception as exc:
        return {"configured": True, "ok": False, "error": str(exc)[:120], "products": []}


def _probe_cpanel_domains() -> dict[str, Any]:
    """Verify Bluehost cPanel API connectivity and list hosted domains if configured."""
    host = os.getenv("BLUEHOST_CPANEL_HOST", "").strip()
    user = os.getenv("BLUEHOST_CPANEL_USER", "").strip()
    token = os.getenv("BLUEHOST_CPANEL_API_TOKEN", "").strip()
    if not (host and user and token):
        return {"configured": False, "ok": False, "domains": []}
    try:
        url = f"https://{host}:2083/execute/DomainInfo/list_domains"
        r = http_get(url, headers={"Authorization": f"cpanel {user}:{token}"}, timeout=8.0)
        data = r.json() if r.status_code == 200 else {}
        doms = data.get("data") or {}
        return {"configured": True, "ok": r.status_code == 200 and bool(data.get("status", 1)), "domains": doms}
    except Exception as exc:
        return {"configured": True, "ok": False, "error": str(exc)[:120], "domains": []}


def _probe_supabase_and_resend() -> dict[str, Any]:
    """Probe Supabase REST and Resend Domains endpoints using configured .env keys."""
    sb_url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    sb_key = os.getenv("SUPABASE_KEY", "").strip()
    sb_res: dict[str, Any] = {"configured": bool(sb_url and sb_key), "ok": False}
    if sb_res["configured"]:
        try:
            r = http_get(f"{sb_url}/rest/v1/", headers={"apikey": sb_key, "Authorization": f"Bearer {sb_key}"}, timeout=6.0)
            sb_res["ok"] = r.status_code in (200, 404)
            sb_res["http_status"] = r.status_code
        except Exception as exc:
            sb_res["error"] = str(exc)[:100]

    rs_key = os.getenv("RESEND_API_KEY", "").strip()
    rs_res: dict[str, Any] = {"configured": bool(rs_key), "ok": False, "domains": []}
    if rs_res["configured"]:
        try:
            r = http_get("https://api.resend.com/domains", headers={"Authorization": f"Bearer {rs_key}"}, timeout=6.0)
            data = r.json() if r.status_code == 200 else {}
            rs_res["ok"] = r.status_code == 200
            rs_res["domains"] = [{"name": d.get("name"), "status": d.get("status")} for d in (data.get("data") or [])]
        except Exception as exc:
            rs_res["error"] = str(exc)[:100]
    return {"supabase": sb_res, "resend": rs_res}


def _probe_render_cloudflare_vercel_spotify() -> dict[str, Any]:
    """Probe Render services, Cloudflare zones, Vercel projects, and Spotify client credentials."""
    rnd_key = os.getenv("RENDER_API_KEY", "").strip()
    rnd_res: dict[str, Any] = {"configured": bool(rnd_key), "ok": False, "services": []}
    if rnd_res["configured"]:
        try:
            r = http_get("https://api.render.com/v1/services?limit=10", headers={"Authorization": f"Bearer {rnd_key}"}, timeout=8.0)
            items = r.json() if r.status_code == 200 and isinstance(r.json(), list) else []
            rnd_res["ok"] = r.status_code == 200
            rnd_res["services"] = [
                {"name": (x.get("service") or x).get("name"), "suspended": (x.get("service") or x).get("suspended")}
                for x in items
            ]
        except Exception as exc:
            rnd_res["error"] = str(exc)[:100]

    cf_key = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
    cf_res: dict[str, Any] = {"configured": bool(cf_key), "ok": False, "zones": []}
    if cf_res["configured"]:
        try:
            r = http_get("https://api.cloudflare.com/client/v4/zones", headers={"Authorization": f"Bearer {cf_key}"}, timeout=8.0)
            data = r.json() if r.status_code == 200 else {}
            cf_res["ok"] = bool(data.get("success"))
            cf_res["zones"] = [{"name": z.get("name"), "status": z.get("status")} for z in (data.get("result") or [])]
        except Exception as exc:
            cf_res["error"] = str(exc)[:100]

    vc_key = os.getenv("VERCEL_TOKEN", "").strip()
    vc_res: dict[str, Any] = {"configured": bool(vc_key), "ok": False, "projects": []}
    if vc_res["configured"]:
        try:
            r = http_get("https://api.vercel.com/v9/projects?limit=10", headers={"Authorization": f"Bearer {vc_key}"}, timeout=8.0)
            data = r.json() if r.status_code == 200 else {}
            vc_res["ok"] = r.status_code == 200
            vc_res["projects"] = [p.get("name") for p in (data.get("projects") or [])]
        except Exception as exc:
            vc_res["error"] = str(exc)[:100]

    sp_id = os.getenv("SPOTIFY_CLIENT_ID", "").strip()
    sp_sec = os.getenv("SPOTIFY_CLIENT_SECRET", "").strip()
    sp_res: dict[str, Any] = {"configured": bool(sp_id and sp_sec), "ok": False}
    if sp_res["configured"]:
        try:
            r = http_post(
                "https://accounts.spotify.com/api/token",
                data={"grant_type": "client_credentials"},
                auth=(sp_id, sp_sec),
                timeout=8.0,
            )
            sp_res["ok"] = r.status_code == 200 and bool(r.json().get("access_token"))
        except Exception as exc:
            sp_res["error"] = str(exc)[:100]

    return {"render": rnd_res, "cloudflare": cf_res, "vercel": vc_res, "spotify": sp_res}


def diagnose_single_product(product_id: str) -> dict[str, Any]:
    """Run live HTTP, SSL, DNS (MX/SPF/DMARC), and revenue health check for one product."""
    prod = crm_repo.get_product_by_id(product_id)
    if not prod:
        return {"ok": False, "error": f"Product '{product_id}' not found"}

    raw_dom = (prod.get("domain") or "").strip()
    host = raw_dom.replace("https://", "").replace("http://", "").split("/")[0].strip()
    url = raw_dom if raw_dom.startswith(("http://", "https://")) else (f"https://{host}" if host else "")

    issues: list[str] = []
    score = 100
    http_res = _probe_single_site(url) if url else {"ok": False, "http_status": 0, "latency_ms": 0, "error": "No URL configured"}
    if not http_res["ok"]:
        score -= 40
        issues.append(f"Site unreachable: {http_res.get('error') or 'HTTP ' + str(http_res.get('http_status'))}")
    elif http_res.get("latency_ms", 0) > 2000:
        score -= 10
        issues.append(f"Slow response ({http_res['latency_ms']}ms > 2000ms)")

    ssl_res = _check_ssl_expiry(host) if host and "." in host else {"ok": False, "days_left": None, "error": "No domain"}
    if host and not ssl_res["ok"]:
        score -= 20
        issues.append(f"SSL issue: {ssl_res.get('error') or 'Expiring soon'}")

    dns_res: dict[str, Any] = {"mx_ok": False, "spf": "", "dmarc": ""}
    if host and "." in host and not host.endswith(".gumroad.com"):
        mxs, mx_err, spf, dmarc = _probe_dns_records(host)
        dns_res = {"mx_ok": len(mxs) > 0, "mx_records": mxs, "mx_error": mx_err, "spf": spf, "dmarc": dmarc}
        if not mxs:
            score -= 15
            issues.append(f"Email MX missing on {host}")
        if not spf:
            score -= 10
            issues.append(f"SPF record missing on {host}")
        if not dmarc:
            score -= 5
            issues.append(f"DMARC record missing on {host}")

    # Persist updated site probe into client_sites if slug matches
    if sites_repo.get_site_by_slug(product_id):
        now_iso = datetime.now(timezone.utc).isoformat()
        sites_repo.update_site_probe_result(
            product_id,
            status="active" if http_res["ok"] else "degraded",
            checked_at=now_iso,
            http_status=int(http_res.get("http_status") or 0),
            latency_ms=int(http_res.get("latency_ms") or 0),
            error=str(http_res.get("error") or ""),
        )

    score = max(0, score)
    rating_10 = round(score / 10.0, 1)
    grade = "GOOD" if score >= 80 else ("WARNING" if score >= 50 else "CRITICAL")
    return {
        "ok": True,
        "product_id": product_id,
        "name": prod.get("name"),
        "domain": host,
        "health_score": score,
        "health_pct": f"{score}%",
        "rating_10": rating_10,
        "grade": grade,
        "issues": issues,
        "http": http_res,
        "ssl": ssl_res,
        "dns": dns_res,
    }


def sync_all_products_with_env() -> dict[str, Any]:
    """Connect using configured .env keys (Gumroad, cPanel, Supabase, Resend, HTTP/DNS) and grade all products."""
    products = crm_repo.list_products_catalog()
    diagnostics = [diagnose_single_product(p["id"]) for p in products]
    integrations = {
        "gumroad": _probe_gumroad_live(),
        "cpanel": _probe_cpanel_domains(),
        **_probe_supabase_and_resend(),
        **_probe_render_cloudflare_vercel_spotify(),
    }
    critical = [d for d in diagnostics if d.get("grade") == "CRITICAL"]
    warnings = [d for d in diagnostics if d.get("grade") == "WARNING"]
    return {
        "ok": True,
        "checked_count": len(diagnostics),
        "good_count": len(diagnostics) - len(critical) - len(warnings),
        "warning_count": len(warnings),
        "critical_count": len(critical),
        "diagnostics": diagnostics,
        "integrations": integrations,
    }
