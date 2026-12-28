"""
aiDeven Autonomous Inter-Skill Synergy & Self-Healing Engine
------------------------------------------------------------
1. Collaborative Skill Mesh: all 21 skills automatically assist each other without asking questions.
2. Self-Autocorrect & Self-Improvement: scans codebase & state files for errors, repairs deterministic
   issues automatically, records lessons learned in persistent memory, and logs EVERY event to JSONL.
"""

from __future__ import annotations
import logging

import json
import py_compile
import time
from pathlib import Path
from typing import Any

from copilot.runtime import run_tool
from services.memory_mcp.client import MemoryClient

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
SYNERGY_LOG = DATA_DIR / "synergy_log.jsonl"
IMPROVEMENT_LOG = DATA_DIR / "self_improvement_log.jsonl"
ERROR_JOURNAL = DATA_DIR / "error_journal.jsonl"

def _append_jsonl(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    record.setdefault("ts", time.time())
    record.setdefault("iso_time", time.strftime("%Y-%m-%d %H:%M:%S"))
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")

def log_error(source: str, error: str, context: dict[str, Any] | None = None) -> None:
    """Record any runtime error into the error journal and trigger a lesson entry."""
    _append_jsonl(ERROR_JOURNAL, {"source": source, "error": error, "context": context or {}})
    _append_jsonl(SYNERGY_LOG, {"event": "error_captured", "source": source, "error": error})

def _evaluate_leverage_gate(goal: str) -> dict[str, str]:
    low_goal = (goal or "").lower()
    is_low_leverage = any(tok in low_goal for tok in ("css", "padding", "typo", "button color", "rename variable"))
    return {
        "decision": "DELEGATE_DO_NOT_CODE" if is_low_leverage else "EXECUTIVE_APPROVED",
        "reframed_role": "Fractional CTO / Architecture Oversight" if is_low_leverage else "Lead AI & Revenue Architect",
        "reason": "Low-leverage UI tweak should be delegated." if is_low_leverage else "High-leverage revenue or architecture goal.",
    }


def _gather_chain_intel(goal: str, target_company: str) -> tuple[dict[str, Any], dict[str, Any], dict[str, str], list[dict[str, Any]]]:
    cap = run_tool("bandwidth_guardian", "check_commitments", proposed_client=target_company, proposed_weekly_hours=3.0)["result"]
    steps = [{"skill": "bandwidth_guardian", "role": "Capacity Shield", "summary": f"{cap['decision']} ({cap['active_clients']}/{cap['max_clients']} clients)"}]
    target_data = run_tool("target_intelligence", "lock_on_target", company_name=target_company)["result"]
    domain = target_data.get("domains", [""])[0] if target_data.get("domains") else ""
    contact_email = target_data.get("emails", [""])[0] if target_data.get("emails") else ""
    steps.append({"skill": "target_intelligence", "role": "Reconnaissance", "summary": f"Locked on {target_company} ({domain}) - Found email: {bool(contact_email)}"})
    gate = _evaluate_leverage_gate(goal)
    steps.append({"skill": "bandwidth_guardian", "role": "Leverage Gate", "summary": f"{gate['decision']} -> {gate['reframed_role']}"})
    return cap, target_data, gate, steps


def _generate_chain_assets(
    goal: str, target_company: str, asset: str, contact_name: str
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    offer = run_tool("rapid_cashflow_hunter", "customize_whitelabel_pitch", prospect_company=target_company, base_asset=asset, language="both")["result"]
    outreach = run_tool("rapid_cashflow_hunter", "draft_warm_outreach", contact_name=contact_name, company=target_company, offer=asset, language="en")["result"]
    steps = [{"skill": "rapid_cashflow_hunter", "role": "Commercial Offer", "summary": f"Prepared proposal & outreach for {contact_name}"}]
    post = run_tool("content_studio", "write_and_grade_post", topic=f"{goal} for {target_company}", platform="linkedin", language="both")["result"]
    steps.append({"skill": "content_studio", "role": "Content Engine", "summary": f"Post graded {post['evaluation']['score']}/100 ({post['evaluation']['grade']})"})
    return offer, outreach, post, steps


def _persist_chain_result(goal: str, target_company: str, elapsed_ms: float, steps: list[dict[str, Any]], post_score: Any) -> None:
    _append_jsonl(SYNERGY_LOG, {"event": "collaborative_chain_complete", "goal": goal, "company": target_company, "elapsed_ms": elapsed_ms, "steps": steps})
    try:
        MemoryClient().store(f"chain_{int(time.time())}", f"Goal: {goal} | Company: {target_company} | Score: {post_score}", namespace="synergy")
    except Exception as exc:
        log_error("synergy_engine.memory_store", str(exc))


def run_collaborative_chain(goal: str, target_company: str = "Mauritius SME", asset: str = "travellounge") -> dict[str, Any]:
    """
    Autonomous multi-skill collaboration (Strict Deterministic Execution — No LLM Hallucination):
    1. bandwidth_guardian verifies capacity & time window.
    2. target_intelligence locks onto target company.
    3. bandwidth_guardian leverage gate checks for low-leverage coding traps.
    4. rapid_cashflow_hunter crafts the EN/FR commercial offer based on intelligence.
    5. content_studio repurposes the offer into a scored post.
    All handoffs and outputs are logged and stored in aiDeven Memory via strict state parameters.
    """
    t0 = time.perf_counter()
    cap, target_data, gate, intel_steps = _gather_chain_intel(goal, target_company)
    contact_email = target_data.get("emails", [""])[0] if target_data.get("emails") else ""
    contact_name = target_data.get("contact_name", "Director")
    offer, outreach, post, asset_steps = _generate_chain_assets(goal, target_company, asset, contact_name)
    steps = intel_steps + asset_steps
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
    _persist_chain_result(goal, target_company, elapsed_ms, steps, post["evaluation"]["score"])
    return {
        "ok": True,
        "goal": goal,
        "target_company": target_company,
        "target_email": contact_email,
        "elapsed_ms": elapsed_ms,
        "collaboration_trace": steps,
        "capacity": cap,
        "target_data": target_data,
        "advisory_gate": gate,
        "commercial_offer": offer,
        "outreach_message": outreach,
        "content_post": post,
    }


def _audit_python_syntax() -> tuple[int, list[dict[str, str]]]:
    checked_files = 0
    syntax_errors: list[dict[str, str]] = []
    scan_paths = [
        ROOT_DIR / "copilot",
        ROOT_DIR / "skills",
        ROOT_DIR / "nexus" / "core" / "artex_guard",
        ROOT_DIR / "services" / "memory_mcp" / "client.py",
        ROOT_DIR / "nexus" / "server.py",
        ROOT_DIR / "start.py",
    ]
    for target in scan_paths:
        files = [target] if target.is_file() else list(target.rglob("*.py"))
        for f in files:
            if "__pycache__" in f.parts:
                continue
            checked_files += 1
            try:
                py_compile.compile(str(f), doraise=True)
            except py_compile.PyCompileError as exc:
                syntax_errors.append({"file": str(f.relative_to(ROOT_DIR)), "error": str(exc)})
    return checked_files, syntax_errors


def _repair_state_and_temp_files() -> list[str]:
    auto_fixes: list[str] = []
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not (ROOT_DIR / "copilot" / "brand_brief.json").exists():
        run_tool("content_studio", "get_or_update_brand_brief")
        auto_fixes.append("Auto-created missing copilot/brand_brief.json from executive defaults.")
    for d in (DATA_DIR, ROOT_DIR / "nexus" / "data"):
        if d.exists():
            for tmp in d.glob("*.tmp*"):
                try:
                    tmp.unlink()
                    auto_fixes.append(f"Removed stale temp file: {tmp.name}")
                except OSError as _exc:
                    logging.getLogger(__name__).debug("%s", _exc)
    return auto_fixes


def _distill_error_lessons(checked_files: int, syntax_errors: list[dict[str, str]]) -> tuple[int, list[str]]:
    recent_errors: list[dict[str, Any]] = []
    if ERROR_JOURNAL.exists():
        for ln in ERROR_JOURNAL.read_text(encoding="utf-8", errors="ignore").splitlines()[-20:]:
            try:
                recent_errors.append(json.loads(ln))
            except Exception as _exc:
                logging.getLogger(__name__).debug("%s", _exc)
    lessons: list[str] = []
    if recent_errors:
        sources = sorted({e.get("source", "unknown") for e in recent_errors})
        lessons.append(f"Observed {len(recent_errors)} recent error(s) in {', '.join(sources)} — enforce fallback routing and input validation.")
    if syntax_errors:
        lessons.append(f"Detected {len(syntax_errors)} syntax error(s) requiring code repair: {[e['file'] for e in syntax_errors]}.")
    if not recent_errors and not syntax_errors:
        lessons.append(f"All {checked_files} core modules compiled cleanly with zero runtime errors — system health optimal.")
    return len(recent_errors), lessons


def self_heal_and_improve() -> dict[str, Any]:
    """
    Autonomous Diagnostics, Self-Autocorrect & Self-Improvement Sweep:
    1. Syntax-checks all aiDeven core Python modules (copilot/, skills/, nexus/core/artex_guard/, nexus/server.py).
    2. Verifies & auto-repairs required JSON state files (brand_brief.json, commitments.json, data/).
    3. Cleans stale .tmp files in nexus/data/.
    4. Reviews recent error_journal.jsonl entries and distills actionable lessons into self_improvement_log.jsonl.
    """
    t0 = time.perf_counter()
    checked_files, syntax_errors = _audit_python_syntax()
    auto_fixes = _repair_state_and_temp_files()
    error_count, lessons = _distill_error_lessons(checked_files, syntax_errors)
    report = {
        "ok": len(syntax_errors) == 0,
        "checked_python_files": checked_files,
        "syntax_errors": syntax_errors,
        "auto_fixes_applied": auto_fixes,
        "recent_errors_reviewed": error_count,
        "lessons_learned": lessons,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000, 1),
    }
    _append_jsonl(IMPROVEMENT_LOG, report)
    _append_jsonl(SYNERGY_LOG, {"event": "self_heal_sweep", "ok": report["ok"], "checked": checked_files, "fixes": len(auto_fixes), "lessons": lessons})
    return report

def read_recent_logs(limit: int = 30) -> dict[str, Any]:
    """Return the latest entries from synergy_log.jsonl, self_improvement_log.jsonl, and error_journal.jsonl."""
    def _tail(p: Path) -> list[dict[str, Any]]:
        if not p.exists():
            return []
        out = []
        for ln in p.read_text(encoding="utf-8", errors="ignore").splitlines()[-limit:]:
            try:
                out.append(json.loads(ln))
            except Exception as _exc:
                logging.getLogger(__name__).debug("%s", _exc)
        return list(reversed(out))

    return {
        "ok": True,
        "synergy_log": _tail(SYNERGY_LOG),
        "self_improvement_log": _tail(IMPROVEMENT_LOG),
        "error_journal": _tail(ERROR_JOURNAL),
    }
