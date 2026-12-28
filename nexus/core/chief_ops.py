"""10 Core Chief-of-Staff & Principal Engineering Functions for aiDeven."""

from __future__ import annotations
import logging

from datetime import date
from pathlib import Path
import py_compile
import re
import subprocess
from typing import Any

from nexus.core.db_path import ROOT_DIR
from nexus.core.tenant_config import load_tenant_config
from nexus.data import chief_repo


def verify_zero_regression_gate() -> dict[str, Any]:
    """1. Run py_compile on core Python modules + UI/UX & HTML/JS integrity audits."""
    from skills.code_quality_guardian.tools import audit_html_js_integrity, audit_ui_ux_standards

    py_errors: list[str] = []
    for folder in ("nexus", "copilot", "addons"):
        base = ROOT_DIR / folder
        if not base.exists():
            continue
        for pyf in base.rglob("*.py"):
            if "__pycache__" in pyf.parts:
                continue
            try:
                py_compile.compile(str(pyf), doraise=True)
            except Exception as exc:
                py_errors.append(f"{pyf.relative_to(ROOT_DIR)}: {exc}")

    ui_ux = audit_ui_ux_standards()
    html_js = audit_html_js_integrity()
    ok = not py_errors and bool(ui_ux.get("ok")) and bool(html_js.get("ok"))
    return {"ok": ok, "py_errors": py_errors, "ui_ux": ui_ux, "html_js": html_js}


def detect_stale_files_over_cap(max_lines: int = 700) -> dict[str, Any]:
    """2. Scan codebase for any .py/.js/.css/.html file exceeding max_lines."""
    oversized: list[dict[str, Any]] = []
    for ext in ("*.py", "*.js", "*.css", "*.html"):
        for fpath in ROOT_DIR.rglob(ext):
            if any(skip in fpath.parts for skip in (".venv", "__pycache__", "node_modules", "output", "legacy_box", "backups")):
                continue
            lines = len(fpath.read_text(encoding="utf-8", errors="ignore").splitlines())
            if lines > max_lines:
                oversized.append({"file": str(fpath.relative_to(ROOT_DIR)), "lines": lines})
    oversized.sort(key=lambda x: x["lines"], reverse=True)
    return {"ok": len(oversized) == 0, "max_lines": max_lines, "oversized_count": len(oversized), "oversized": oversized}


def scan_api_sql_leaks() -> dict[str, Any]:
    """3. Enforce separation of concerns: detect any raw sqlite3/.execute() inside nexus/api or server.py."""
    targets = list((ROOT_DIR / "nexus" / "api").glob("*.py")) + [ROOT_DIR / "nexus" / "server.py"]
    leaks: list[dict[str, Any]] = []
    for fpath in sorted(targets):
        txt = fpath.read_text(encoding="utf-8", errors="ignore")
        hits = len(re.findall(r"sqlite3\.connect|\b(?:conn|cur|cursor)\.execute\(", txt))
        if hits:
            leaks.append({"file": str(fpath.relative_to(ROOT_DIR)), "sql_hits": hits})
    return {"ok": len(leaks) == 0, "leak_count": len(leaks), "leaks": leaks}


def audit_white_label_readiness() -> dict[str, Any]:
    """4. Verify tenant_config.json completeness, logos on disk, and absence of hardcoded settlement leaks."""
    cfg = load_tenant_config()
    missing_keys = [k for k in ("primary_issuer", "brand", "issuers", "settlement") if not cfg.get(k)]
    missing_logos: list[str] = []
    for key, issuer in (cfg.get("issuers") or {}).items():
        logo_file = issuer.get("logo_file") or ""
        if logo_file and not (ROOT_DIR / "output" / "brand" / logo_file).is_file():
            missing_logos.append(f"{key}:{logo_file}")
    hardcoded_js: list[str] = []
    for jsf in sorted((ROOT_DIR / "nexus" / "static" / "js").glob("*.js")):
        txt = jsf.read_text(encoding="utf-8", errors="ignore")
        if "000450431134" in txt or "Pamela Pawaray" in txt:
            hardcoded_js.append(jsf.name)
    ok = not missing_keys and not hardcoded_js
    return {"ok": ok, "missing_keys": missing_keys, "missing_logos": missing_logos, "hardcoded_js": hardcoded_js}


def reconcile_receivables_and_overdue() -> dict[str, Any]:
    """5. Identify unpaid invoices, overdue counts, total pending MUR, and top 5 collection targets."""
    today = date.today().isoformat()
    invoices = chief_repo.list_unpaid_invoices()
    overdue = [inv for inv in invoices if (inv.get("due_date") or "") and str(inv["due_date"]) < today]
    total_pending = sum(float(inv.get("total_mur") or 0.0) for inv in invoices)
    overdue_total = sum(float(inv.get("total_mur") or 0.0) for inv in overdue)
    return {
        "ok": True,
        "unpaid_count": len(invoices),
        "overdue_count": len(overdue),
        "total_pending_mur": round(total_pending, 2),
        "overdue_mur": round(overdue_total, 2),
        "top_targets": invoices[:5],
    }


def check_client_sla_and_dns_health() -> dict[str, Any]:
    """6. Summarize client_sites status, paused/degraded platforms, and unresolved incidents."""
    sites, incidents = chief_repo.list_sites_and_unresolved_incidents()
    paused = [s for s in sites if s.get("status") == "paused"]
    degraded = [s for s in sites if s.get("status") not in ("active", "paused")]
    return {
        "ok": len(degraded) == 0,
        "total_sites": len(sites),
        "active_count": len(sites) - len(paused) - len(degraded),
        "paused_sites": paused,
        "degraded_sites": degraded,
        "unresolved_incidents": incidents,
    }


def generate_daily_cashflow_brief() -> dict[str, Any]:
    """7. Combine collected cash, active MRR, open quotes, and unpaid receivables into one cash brief."""
    totals = chief_repo.get_cashflow_totals()
    receivables = reconcile_receivables_and_overdue()
    return {
        "ok": True,
        "collected_mur": totals["collected_mur"],
        "tx_count": totals["tx_count"],
        "active_mrr_mur": totals["active_mrr_mur"],
        "projected_arr_mur": round(totals["active_mrr_mur"] * 12, 2),
        "open_quotes": totals["open_quotes"],
        "open_quotes_mur": totals["open_quotes_mur"],
        "pending_receivables_mur": receivables["total_pending_mur"],
        "overdue_count": receivables["overdue_count"],
    }


def verify_dpa_and_secret_hygiene() -> dict[str, Any]:
    """8. Check .gitignore rules and verify no .env, .db, or key files are tracked in git."""
    gitignore = ROOT_DIR / ".gitignore"
    gi_txt = gitignore.read_text(encoding="utf-8", errors="ignore") if gitignore.is_file() else ""
    required_patterns = (".env", "*.db", "whatsapp_auth")
    missing_patterns = [p for p in required_patterns if p not in gi_txt]
    tracked_secrets: list[str] = []
    try:
        out = subprocess.check_output(["git", "ls-files"], cwd=str(ROOT_DIR), text=True, timeout=5)
        for line in out.splitlines():
            low = line.strip().lower()
            if low.endswith((".env", ".key", ".pem", ".db", ".sqlite")) or "whatsapp_auth/" in low:
                tracked_secrets.append(line.strip())
    except Exception as _exc:
        logging.getLogger(__name__).debug("%s", _exc)
    return {
        "ok": not missing_patterns and not tracked_secrets,
        "missing_gitignore_patterns": missing_patterns,
        "tracked_secrets": tracked_secrets,
    }


def run_pre_outreach_safety_check(email_or_domain: str) -> dict[str, Any]:
    """9. Pre-send safety gate: paused-client check + email syntax/MX/suppression validation."""
    from nexus.api.sites_helpers import is_domain_or_email_paused
    from nexus.core.email_guard import validate_outbound_email

    target = (email_or_domain or "").strip()
    if not target:
        return {"ok": False, "allowed": False, "reason": "Empty email or domain"}
    paused, site = is_domain_or_email_paused(target)
    if paused and site:
        return {"ok": True, "allowed": False, "reason": f"Client site paused: {site.get('name')}", "site": site}
    if "@" in target:
        guard = validate_outbound_email(target, check_mx=True)
        return {"ok": True, "allowed": bool(guard.get("ok")), "reason": guard.get("reason", "verified"), "guard": guard}
    return {"ok": True, "allowed": True, "reason": "Domain not paused"}


def build_morning_execution_plan() -> dict[str, Any]:
    """10. Aggregate SLA, cashflow, collections, and hygiene into a prioritized 5-step execution plan."""
    sla = check_client_sla_and_dns_health()
    cash = generate_daily_cashflow_brief()
    hygiene = verify_dpa_and_secret_hygiene()
    actions: list[str] = []
    if sla["degraded_sites"]:
        actions.append(f"URGENT SLA: Investigate {len(sla['degraded_sites'])} degraded client site(s).")
    if cash["overdue_count"] > 0:
        actions.append(f"COLLECTIONS: Follow up on {cash['overdue_count']} overdue invoice(s) (Rs {cash['pending_receivables_mur']:,.0f} MUR pending).")
    if cash["open_quotes"] > 0:
        actions.append(f"PIPELINE: Convert {cash['open_quotes']} open quote(s) worth Rs {cash['open_quotes_mur']:,.0f} MUR.")
    if not hygiene["ok"]:
        actions.append("SECURITY: Fix secret/gitignore hygiene warnings immediately.")
    if not actions:
        actions.append("GROWTH: All systems green — run targeted outreach batch & SLA retainer expansion.")
    return {"ok": True, "actions": actions, "sla_summary": sla, "cash_summary": cash, "hygiene_ok": hygiene["ok"]}


def get_platform_scorecard() -> dict[str, Any]:
    """11. Compute live Engineering (out of 10) and Commercial Exit Readiness scorecard."""
    gate = verify_zero_regression_gate()
    caps = detect_stale_files_over_cap(700)
    leaks = scan_api_sql_leaks()
    wl = audit_white_label_readiness()
    hygiene = verify_dpa_and_secret_hygiene()
    cash = generate_daily_cashflow_brief()
    sla = check_client_sla_and_dns_health()

    eng_checks = {
        "zero_regression_gate": bool(gate["ok"]),
        "file_size_cap_700": bool(caps["ok"]),
        "zero_api_sql_leaks": bool(leaks["ok"]),
        "white_label_ready": bool(wl["ok"]),
        "dpa_secret_hygiene": bool(hygiene["ok"]),
    }
    eng_score = round(10.0 * sum(1 for v in eng_checks.values() if v) / len(eng_checks), 1)
    active_sites = int(sla.get("active_count") or 0)
    potential_sla_mrr_mur = round(max(cash["active_mrr_mur"], active_sites * 12500.0), 2)
    return {
        "ok": True,
        "engineering_score_10": eng_score,
        "engineering_checks": eng_checks,
        "commercial_metrics": {
            "collected_mur": cash["collected_mur"],
            "active_mrr_mur": cash["active_mrr_mur"],
            "projected_arr_mur": cash["projected_arr_mur"],
            "open_quotes_mur": cash["open_quotes_mur"],
            "active_sites": active_sites,
            "target_sla_mrr_mur": potential_sla_mrr_mur,
            "target_exit_band_mur": [round(potential_sla_mrr_mur * 12 * 3.5, 0), round(potential_sla_mrr_mur * 12 * 5.5, 0)],
        },
    }
