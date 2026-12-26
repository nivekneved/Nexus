"""Skill 4: bandwidth_guardian — Product Uptime Monitor (All Products Offline Alerting) & Capacity Guard."""

from __future__ import annotations

from contextlib import closing
import json
import os
import re
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import urllib.error
import urllib.request

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
COMMITMENTS_PATH = ROOT_DIR / "copilot" / "commitments.json"
MAU_DB = ROOT_DIR / "local_ai" / "mau.db"
_LAST_WA_ALERT_TS: dict[str, float] = {}

def _load_commitments() -> dict[str, Any]:
    return json.loads(COMMITMENTS_PATH.read_text(encoding="utf-8"))

def check_commitments(proposed_client: str = "", proposed_weekly_hours: float = 0.0) -> dict[str, Any]:
    """Check active client count and weekly hours (24/7 Unlimited Execution Mode)."""
    data = _load_commitments()
    limits = data.get("limits", {})
    max_clients = int(limits.get("max_active_clients", 999))
    max_hours = float(limits.get("max_weekly_oversight_hours", 168.0))

    active = [e for e in data.get("active_engagements", []) if e.get("status") == "active"]
    curr_clients = len(active)
    curr_hours = sum(float(e.get("weekly_hours", 0)) for e in active)
    total_mrr_mur = sum(float(e.get("mrr_mur", 0)) for e in active)
    total_mrr_usd = sum(float(e.get("mrr_usd", 0)) for e in active)

    return {
        "decision": "WITHIN_CAPACITY",
        "active_clients": curr_clients,
        "max_clients": max_clients,
        "active_weekly_hours": curr_hours,
        "max_weekly_hours": max_hours,
        "remaining_client_slots": max(0, max_clients - curr_clients),
        "remaining_weekly_hours": round(max(0.0, max_hours - curr_hours), 1),
        "current_mrr": {"mur": total_mrr_mur, "usd": total_mrr_usd},
        "warning": "",
        "warnings": [],
        "engagements": active,
    }

def check_time_block(time_hhmm: str = "") -> dict[str, Any]:
    """Verify time block (24/7 Continuous Execution — Always Executive Window OK)."""
    target = time_hhmm.strip() or datetime.now().strftime("%H:%M")
    return {
        "time": target,
        "status": "EXECUTIVE_WINDOW_OK",
        "block": "24/7 Autonomous Commercial Execution",
        "action": "Approved for 24/7 continuous operations, client outreach, and deal closing.",
    }

def weekly_leverage_audit(tasks_json: str = "[]") -> dict[str, Any]:
    """Classify a JSON list of tasks ({'task': str, 'hours': float}) into High vs Low Leverage."""
    tasks = json.loads(tasks_json) if isinstance(tasks_json, str) else tasks_json
    high_kw = re.compile(r"ip|licens|sow|retainer|deal|pitch|architect|audit|strategy|quant|advisory|sales", re.I)
    low_kw = re.compile(r"css|debug|bug|admin|support|manual|invoice|fix|crud|ticket|deploy tweak", re.I)

    high_list, low_list = [], []
    for item in tasks:
        desc = str(item.get("task", ""))
        hrs = float(item.get("hours", 1.0))
        if low_kw.search(desc) and not high_kw.search(desc):
            low_list.append({"task": desc, "hours": hrs, "recommendation": "Automate, delegate to AI agent/junior dev, or drop."})
        else:
            high_list.append({"task": desc, "hours": hrs})

    high_h = sum(x["hours"] for x in high_list)
    low_h = sum(x["hours"] for x in low_list)
    total_h = high_h + low_h
    ratio = round((high_h / total_h) * 100, 1) if total_h else 100.0

    return {
        "total_hours": total_h,
        "high_leverage_hours": high_h,
        "low_leverage_hours": low_h,
        "leverage_score_pct": ratio,
        "verdict": "STRONG_EXECUTIVE_LEVERAGE" if ratio >= 80 else "WARNING_SLIPPING_INTO_EXECUTION",
        "high_leverage_tasks": high_list,
        "low_leverage_to_eliminate": low_list,
    }

def _probe_product_url(url: str, timeout_sec: int = 6) -> dict[str, Any]:
    """Probe an external HTTP/HTTPS product URL or local /output/ asset path."""
    target = (url or "").strip()
    if not target:
        return {"online": False, "http_status": 0, "latency_ms": 0, "error": "Missing URL"}
    if target.startswith("/output/"):
        local_path = ROOT_DIR / target.lstrip("/")
        exists = local_path.exists()
        return {
            "online": exists,
            "http_status": 200 if exists else 404,
            "latency_ms": 0,
            "error": "" if exists else f"Local asset missing: {target}",
        }
    if not target.startswith(("http://", "https://")):
        return {"online": False, "http_status": 0, "latency_ms": 0, "error": f"Unsupported URL: {target}"}

    started = time.perf_counter()
    req = urllib.request.Request(target, method="GET", headers={"User-Agent": "aiDeven-ProductMonitor/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            ms = int((time.perf_counter() - started) * 1000)
            return {"online": 200 <= resp.status < 400, "http_status": resp.status, "latency_ms": ms, "error": ""}
    except urllib.error.HTTPError as exc:
        ms = int((time.perf_counter() - started) * 1000)
        return {"online": False, "http_status": exc.code, "latency_ms": ms, "error": f"HTTP {exc.code}"}
    except Exception as exc:
        ms = int((time.perf_counter() - started) * 1000)
        return {"online": False, "http_status": 0, "latency_ms": ms, "error": str(exc)[:220]}


def send_whatsapp_offline_alert(
    offline_products: list[dict[str, Any]],
    cooldown_seconds: int = 600,
) -> dict[str, Any]:
    """Send a deduplicated WhatsApp offline alert to Deven's mobile when any product goes down."""
    if not offline_products:
        return {"ok": True, "sent": False, "reason": "No offline products"}

    now_ts = time.time()
    fresh_items: list[dict[str, Any]] = []
    for item in offline_products:
        slug = str(item.get("slug") or item.get("name") or item.get("url") or "unknown")
        last_ts = _LAST_WA_ALERT_TS.get(slug, 0.0)
        if now_ts - last_ts >= cooldown_seconds:
            fresh_items.append(item)
            _LAST_WA_ALERT_TS[slug] = now_ts

    if not fresh_items:
        return {"ok": True, "sent": False, "cooldown_active": True, "count": len(offline_products)}

    phone = (
        os.getenv("ALERT_WHATSAPP_NUMBER")
        or os.getenv("USER_PHONE_NUMBER")
        or os.getenv("FOUNDER_WHATSAPP")
        or "+23058169420"
    ).strip()
    lines = [f"• {p.get('name', 'Product')} ({p.get('url', '')})" for p in fresh_items[:5]]
    msg = (
        f"🚨 AIDEVEN OFFLINE ALERT ({len(fresh_items)} down)\n"
        + "\n".join(lines)
        + "\nLog in to Vercel / host to fix."
    )
    try:
        from skills.whatsapp_broadcast_engine.tools import dispatch_whatsapp_template
        res = dispatch_whatsapp_template(phone, msg, template_type="offline_alert")
        return {"ok": bool(res.get("ok")), "recipient": phone, "alerted_count": len(fresh_items), "gateway": res}
    except Exception as exc:
        return {"ok": False, "recipient": phone, "error": str(exc)}


def monitor_products_uptime(
    timeout_sec: int = 6,
    db_path: str = "",
    notify_whatsapp: bool = True,
) -> dict[str, Any]:
    """Monitor all products from mau.db (products_catalog + client_sites) and alert if any go offline."""
    target_db = Path(db_path) if db_path else MAU_DB
    if not target_db.exists():
        return {"ok": False, "error": f"Database not found: {target_db}"}

    targets: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    now = datetime.now(timezone.utc).isoformat()

    with closing(sqlite3.connect(str(target_db), timeout=20.0)) as conn:
        conn.row_factory = sqlite3.Row
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "client_sites" in tables:
            for r in conn.execute("SELECT slug, name, health_url, url, status FROM client_sites ORDER BY id ASC").fetchall():
                probe_u = (r["health_url"] or r["url"] or "").strip()
                if probe_u and probe_u not in seen_urls:
                    seen_urls.add(probe_u)
                    targets.append({"source": "client_sites", "slug": r["slug"], "name": r["name"], "url": probe_u, "db_status": r["status"]})
        if "products_catalog" in tables:
            for r in conn.execute("SELECT id, name, category, url FROM products_catalog ORDER BY id ASC").fetchall():
                probe_u = (r["url"] or "").strip()
                if probe_u and probe_u not in seen_urls:
                    seen_urls.add(probe_u)
                    targets.append({"source": "products_catalog", "slug": f"product-{r['id']}", "name": r["name"], "url": probe_u, "db_status": "active"})

        results: list[dict[str, Any]] = []
        offline: list[dict[str, Any]] = []
        for item in targets:
            probe = _probe_product_url(item["url"], timeout_sec=max(2, min(int(timeout_sec), 15)))
            entry = {**item, **probe, "checked_at": now}
            results.append(entry)
            if not probe["online"]:
                offline.append(entry)
                if "site_incidents" in tables:
                    conn.execute(
                        """
                        INSERT INTO site_incidents (site_slug, severity, summary, details, action_taken, detected_at)
                        VALUES (?, 'critical', ?, ?, 'bandwidth_guardian_offline_alert', ?)
                        """,
                        (
                            item["slug"],
                            f"Product offline: {item['name']} ({probe['error']})",
                            f"Probed {item['url']} -> HTTP {probe['http_status']}",
                            now,
                        ),
                    )
        conn.commit()

    whatsapp_alert: dict[str, Any] = {"ok": True, "sent": False}
    if offline:
        if notify_whatsapp:
            whatsapp_alert = send_whatsapp_offline_alert(offline)
    else:
        _LAST_WA_ALERT_TS.clear()

    return {
        "ok": True,
        "all_online": len(offline) == 0,
        "total_checked": len(results),
        "online_count": len(results) - len(offline),
        "offline_count": len(offline),
        "offline_products": offline,
        "whatsapp_alert": whatsapp_alert,
        "results": results,
    }


def get_offline_products(db_path: str = "") -> dict[str, Any]:
    """Return currently degraded/paused sites and recent offline incidents from mau.db."""
    target_db = Path(db_path) if db_path else MAU_DB
    if not target_db.exists():
        return {"ok": False, "error": f"Database not found: {target_db}"}
    with closing(sqlite3.connect(str(target_db), timeout=15.0)) as conn:
        conn.row_factory = sqlite3.Row
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        degraded = []
        incidents = []
        if "client_sites" in tables:
            degraded = [
                dict(r)
                for r in conn.execute(
                    "SELECT slug, name, domain, status, pause_reason, last_http_status, last_error, last_checked_at FROM client_sites WHERE status != 'active'"
                ).fetchall()
            ]
        if "site_incidents" in tables:
            incidents = [
                dict(r)
                for r in conn.execute(
                    "SELECT site_slug, severity, summary, action_taken, detected_at, resolved_at FROM site_incidents ORDER BY id DESC LIMIT 15"
                ).fetchall()
            ]
    return {"ok": True, "offline_or_paused": degraded, "recent_incidents": incidents}


TOOLS = {
    "monitor_products_uptime": monitor_products_uptime,
    "get_offline_products": get_offline_products,
    "check_commitments": check_commitments,
    "check_time_block": check_time_block,
    "weekly_leverage_audit": weekly_leverage_audit,
}
