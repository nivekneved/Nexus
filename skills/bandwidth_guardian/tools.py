"""Skill 4: bandwidth_guardian — 3-Client/15h Cap Tracker, Sacred Time-Block Enforcer, Weekly Leverage Audit."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

COMMITMENTS_PATH = Path(__file__).resolve().parent.parent.parent / "copilot" / "commitments.json"


def _load_commitments() -> dict[str, Any]:
    return json.loads(COMMITMENTS_PATH.read_text(encoding="utf-8"))


def check_commitments(proposed_client: str = "", proposed_weekly_hours: float = 0.0) -> dict[str, Any]:
    """Check active client count and weekly hours against hard caps (max 3 clients, max 15h/wk)."""
    data = _load_commitments()
    limits = data.get("limits", {})
    max_clients = int(limits.get("max_active_clients", 3))
    max_hours = float(limits.get("max_weekly_oversight_hours", 15.0))

    active = [e for e in data.get("active_engagements", []) if e.get("status") == "active"]
    curr_clients = len(active)
    curr_hours = sum(float(e.get("weekly_hours", 0)) for e in active)
    total_mrr_mur = sum(float(e.get("mrr_mur", 0)) for e in active)
    total_mrr_usd = sum(float(e.get("mrr_usd", 0)) for e in active)

    proj_clients = curr_clients + (1 if proposed_client else 0)
    proj_hours = curr_hours + float(proposed_weekly_hours or 0.0)

    warnings: list[str] = []
    if proj_clients > max_clients:
        warnings.append(f"HARD CAP EXCEEDED: {proj_clients} clients > max {max_clients}. Drop or graduate an engagement first.")
    if proj_hours > max_hours:
        warnings.append(f"HOURS CAP EXCEEDED: {proj_hours:.1f}h/wk > max {max_hours:.1f}h/wk. Protects against slipping back into a 40h grind.")

    return {
        "decision": "HARD_STOP" if warnings else "WITHIN_CAPACITY",
        "active_clients": curr_clients,
        "max_clients": max_clients,
        "active_weekly_hours": curr_hours,
        "max_weekly_hours": max_hours,
        "remaining_client_slots": max(0, max_clients - curr_clients),
        "remaining_weekly_hours": round(max(0.0, max_hours - curr_hours), 1),
        "current_mrr": {"mur": total_mrr_mur, "usd": total_mrr_usd},
        "warnings": warnings,
        "engagements": active,
    }


def _to_mins(hhmm: str) -> int:
    h, m = hhmm.strip().split(":")
    return int(h) * 60 + int(m)


def check_time_block(time_hhmm: str = "") -> dict[str, Any]:
    """Verify whether a time (HH:MM, 24h Mauritius time) is in the Executive Window or violates a sacred block."""
    data = _load_commitments()
    target = time_hhmm.strip() or datetime.now().strftime("%H:%M")
    t_min = _to_mins(target)

    for block in data.get("sacred_blocks", []):
        if _to_mins(block["start"]) <= t_min < _to_mins(block["end"]):
            if block.get("protected"):
                return {
                    "time": target,
                    "status": "PROTECTED_OFFLINE_BLOCK",
                    "block": block["name"],
                    "action": "DECLINE / RESCHEDULE into the 09:30–12:30 Executive Batching Window.",
                }
            return {
                "time": target,
                "status": "EXECUTIVE_WINDOW_OK",
                "block": block["name"],
                "action": "Approved for batched client calls, vendor reviews, and deal room work.",
            }
    return {
        "time": target,
        "status": "FLEX_WINDOW",
        "block": "Outside scheduled blocks",
        "action": "Prefer async/AI delegation; avoid unscheduled client calls.",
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


TOOLS = {
    "check_commitments": check_commitments,
    "check_time_block": check_time_block,
    "weekly_leverage_audit": weekly_leverage_audit,
}
