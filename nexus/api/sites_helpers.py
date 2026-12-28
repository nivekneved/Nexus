"""Helper functions and constants for Client Sites Monitor & Signed Maintenance Switch."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
from pathlib import Path
import time
from typing import Any

from nexus.core.db_path import get_mau_db_path
from nexus.core.http_pool import http_get, http_post
from nexus.data import sites_repo

MAU_DB = get_mau_db_path()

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
    sites_repo.ensure_sites_schema(DEFAULT_CLIENT_SITES, db_path=db_path)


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
    for row in sites_repo.list_paused_sites(db_path=db_path):
        dom = (row["domain"] or "").strip().lower()
        slug = (row["slug"] or "").strip().lower()
        if dom and (dom in domain_part or domain_part in dom or dom in cleaned):
            return True, row
        if slug and slug in cleaned:
            return True, row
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
    try:
        resp = http_post(
            url,
            content=payload,
            headers={
                "Content-Type": "application/json",
                "X-AiDeven-Timestamp": ts,
                "X-AiDeven-Signature": f"sha256={sig}",
                "User-Agent": "aiDeven-SiteSwitch/1.0",
            },
            timeout=6.0,
        )
        if resp.status_code >= 400:
            return {"status": "error", "http_status": resp.status_code, "message": f"HTTP {resp.status_code}"}
        return {"status": "applied", "http_status": resp.status_code, "response": resp.text[:300]}
    except Exception as exc:
        return {"status": "unreachable", "message": str(exc)}


def _probe_single_site(url: str) -> dict[str, Any]:
    """Probe a site URL and return status code, latency, and error info."""
    target = (url or "").strip()
    if not target:
        return {"ok": False, "http_status": 0, "latency_ms": 0, "error": "Empty URL"}
    started = time.perf_counter()
    try:
        resp = http_get(
            target,
            headers={"User-Agent": "aiDeven-HealthMonitor/1.0"},
            timeout=6.0,
        )
        latency_ms = int((time.perf_counter() - started) * 1000)
        ok = 200 <= resp.status_code < 400
        return {
            "ok": ok,
            "http_status": resp.status_code,
            "latency_ms": latency_ms,
            "error": "" if ok else f"HTTP {resp.status_code}",
        }
    except Exception as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return {"ok": False, "http_status": 0, "latency_ms": latency_ms, "error": str(exc)[:240]}


def _check_and_persist_site(row: dict[str, Any], now: str, db_path: Path = MAU_DB) -> dict[str, Any]:
    """Probe a single site, update its status in client_sites, and log any incident."""
    probe_url = row["health_url"] or row["url"]
    probe = _probe_single_site(probe_url)
    new_status = row["status"]
    if row["status"] != "paused":
        new_status = "active" if probe["ok"] else "degraded"
    sites_repo.update_site_probe_result(
        row["slug"],
        status=new_status,
        checked_at=now,
        http_status=probe["http_status"],
        latency_ms=probe["latency_ms"],
        error=probe["error"],
        db_path=db_path,
    )
    if not probe["ok"]:
        sites_repo.insert_site_incident(
            row["slug"],
            severity="critical",
            summary=f"Health check failed ({probe['error'] or 'unreachable'})",
            details=f"Probed {probe_url} -> HTTP {probe['http_status']} in {probe['latency_ms']}ms",
            action_taken="alert_logged",
            detected_at=now,
            db_path=db_path,
        )
    return {"slug": row["slug"], "name": row["name"], "url": probe_url, "status": new_status, **probe}


def _notify_offline_sites(offline_items: list[dict[str, Any]]) -> dict[str, Any]:
    """Send WhatsApp alert if any checked sites are offline."""
    if not offline_items:
        return {"ok": True, "sent": False}
    try:
        from skills.bandwidth_guardian.tools import send_whatsapp_offline_alert
        return send_whatsapp_offline_alert(offline_items)
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _resolve_dns_record(qname: str, rtype: str) -> Any:
    """Resolve a DNS record using system DNS with public DNS fallback."""
    import dns.resolver

    for use_public in (False, True):
        try:
            if not use_public:
                return dns.resolver.resolve(qname, rtype, lifetime=5.0)
            pub = dns.resolver.Resolver(configure=False)
            pub.nameservers = ["8.8.8.8", "1.1.1.1"]
            return pub.resolve(qname, rtype, lifetime=5.0)
        except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN):
            if use_public:
                raise


def _probe_dns_records(domain: str) -> tuple[list[str], str, str, str]:
    """Probe MX, SPF, and DMARC records for a domain."""
    mxs: list[str] = []
    mx_error = ""
    try:
        ans = _resolve_dns_record(domain, "MX")
        mxs = [str(r.exchange).rstrip(".") for r in sorted(ans, key=lambda x: x.preference)]
    except Exception as exc:
        mx_error = f"{type(exc).__name__}: {exc}"

    spf = ""
    try:
        txts = [b"".join(r.strings).decode("utf-8", "ignore") for r in _resolve_dns_record(domain, "TXT")]
        spf = next((t for t in txts if "v=spf1" in t.lower()), "")
    except Exception:
        pass

    dmarc = ""
    try:
        txts = [b"".join(r.strings).decode("utf-8", "ignore") for r in _resolve_dns_record(f"_dmarc.{domain}", "TXT")]
        dmarc = next((t for t in txts if "v=dmarc1" in t.lower()), "")
    except Exception:
        pass

    return mxs, mx_error, spf, dmarc


def _probe_smtp_ports(mxs: list[str]) -> list[dict[str, Any]]:
    """Probe SMTP ports 25 and 587 on the primary MX host."""
    import socket

    if not mxs:
        return []
    mx_host = mxs[0]
    probes: list[dict[str, Any]] = []
    for port in (25, 587):
        try:
            with socket.create_connection((mx_host, port), timeout=4.0) as sock:
                banner = sock.recv(200).decode("utf-8", "ignore").strip()
            probes.append({"host": mx_host, "port": port, "open": True, "banner": banner[:100]})
        except Exception as exc:
            probes.append({"host": mx_host, "port": port, "open": False, "error": f"{type(exc).__name__}: {exc}"})
    return probes


def _send_diagnostic_email(
    site_name: str,
    domain: str,
    to_email: str,
    mxs: list[str],
    mx_error: str,
    spf: str,
    dmarc: str,
) -> dict[str, Any]:
    """Send a live email diagnostic report via configured Gmail SMTP credentials."""
    import smtplib
    from email.message import EmailMessage

    sender = (os.getenv("EMAIL_USER") or "").strip()
    pwd = (os.getenv("EMAIL_PASSWORD") or "").strip()
    target = (to_email or sender).strip()
    if not (sender and pwd and target):
        return {"sent": False, "error": "EMAIL_USER or EMAIL_PASSWORD not configured in .env"}
    try:
        msg = EmailMessage()
        msg["Subject"] = f"[aiDeven Email Probe] {site_name} ({domain})"
        msg["From"] = sender
        msg["To"] = target
        msg.set_content(
            f"Live email diagnostic for {site_name} ({domain}):\n"
            f"- MX: {', '.join(mxs) if mxs else 'NONE (' + mx_error + ')'}\n"
            f"- SPF: {spf or 'MISSING'}\n"
            f"- DMARC: {dmarc or 'MISSING'}\n"
        )
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10) as smtp:
            smtp.login(sender, pwd)
            smtp.send_message(msg)
        return {"sent": True, "to": target}
    except Exception as exc:
        return {"sent": False, "error": str(exc)}


def build_site_maintenance_snippet(stack: str, env_key: str) -> str:
    """Build a drop-in signed HMAC maintenance endpoint snippet for a client site's stack."""
    if stack == "nextjs":
        return f"""// Next.js App Router: app/api/aideven/maintenance/route.ts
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
    return f"""// Node/Express: /api/aideven/maintenance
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
