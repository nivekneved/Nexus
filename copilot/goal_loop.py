"""
aiDeven Recursive Goal-Seeking Loop
-----------------------------------
Bounded Plan -> Execute -> Critique -> Self-Prompt -> Iterate loop
backed by `aideven_core.db` (`Objective`, `Task`), `HumanOperatingPolicy`,
and `deven_mind` persona alignment.
"""
from __future__ import annotations
import logging

import json
import time
from typing import Any

from copilot.deven_mind import audit_deven_alignment
from copilot.synergy_engine import SYNERGY_LOG, _append_jsonl
from nexus.core.database import Objective, SessionLocal, Task
from nexus.core.orchestrator import orchestrator
from nexus.core.policy_engine import PermissionLevel

_FORBIDDEN_PLACEHOLDERS = (
    "sample e2e",
    "lorem ipsum",
    "example.com",
    "placeholder",
    "tbd_fake",
)


def build_refined_prompt(goal: str, step_title: str, issues: list[str], attempt: int) -> str:
    """Build a targeted self-prompt addressing specific critique failures."""
    issue_text = "; ".join(issues) if issues else "Output lacked concrete verified details"
    return (
        f"[Iteration {attempt}] Refine '{step_title}' for goal '{goal}'. "
        f"Fix: {issue_text}. Return concrete, verified, non-placeholder data."
    )


def critique_step_output(
    goal: str,
    step_title: str,
    output: dict[str, Any] | Any,
    min_score: float = 0.80,
) -> dict[str, Any]:
    """Score a single task execution output against truth, substance, and Deven Mind alignment."""
    issues: list[str] = []
    score = 1.0

    if not isinstance(output, dict) or not output.get("ok", True):
        issues.append("Task execution returned ok=False or non-dict payload")
        score -= 0.50

    serialized = json.dumps(output, ensure_ascii=False, default=str) if output is not None else ""
    low_text = serialized.lower()

    if len(serialized.strip()) < 20:
        issues.append("Output payload is too sparse (<20 chars)")
        score -= 0.30

    for marker in _FORBIDDEN_PLACEHOLDERS:
        if marker in low_text:
            issues.append(f"Detected forbidden placeholder token: {marker}")
            score -= 0.35
            break

    try:
        align = audit_deven_alignment(serialized[:1200])
        if isinstance(align, dict) and align.get("ok") and not align.get("aligned", True):
            issues.append(f"Persona alignment warning: {align.get('reason', 'tone/rule mismatch')}")
            score -= 0.15
    except Exception as _exc:
        logging.getLogger(__name__).debug("%s", _exc)

    final_score = round(max(0.0, min(1.0, score)), 2)
    passed = final_score >= float(min_score) and len(issues) == 0
    next_prompt = "" if passed else build_refined_prompt(goal, step_title, issues, attempt=2)
    return {
        "passed": passed,
        "score": final_score,
        "issues": issues,
        "next_prompt": next_prompt,
    }


def _queue_refinement_task(objective_id: int, title: str, refined_prompt: str) -> int:
    """Persist one bounded self-prompted refinement task onto the active objective."""
    with SessionLocal() as db:
        t = Task(
            objective_id=objective_id,
            title=title[:240],
            assigned_agent="CEO_Agent",
            permission_level_required=PermissionLevel.AUTONOMOUS,
            context_data_json=json.dumps({"refined_prompt": refined_prompt}),
            status="queued",
        )
        db.add(t)
        db.commit()
        db.refresh(t)
        return t.id


def _finalize_objective_status(objective_id: int, status: str) -> None:
    """Update the Objective status row in aideven_core.db."""
    with SessionLocal() as db:
        obj = db.query(Objective).filter(Objective.id == objective_id).first()
        if obj:
            obj.status = status
            db.commit()


def get_goal_loop_status(objective_id: int) -> dict[str, Any]:
    """Read an Objective and all its Task states from aideven_core.db."""
    with SessionLocal() as db:
        obj = db.query(Objective).filter(Objective.id == objective_id).first()
        if not obj:
            return {"ok": False, "error": f"Objective {objective_id} not found"}
        tasks = (
            db.query(Task)
            .filter(Task.objective_id == objective_id)
            .order_by(Task.id.asc())
            .all()
        )
        return {
            "ok": True,
            "objective": {
                "id": obj.id,
                "title": obj.title,
                "description": obj.description,
                "status": obj.status,
            },
            "tasks": [
                {
                    "id": t.id,
                    "title": t.title,
                    "assigned_agent": t.assigned_agent,
                    "permission_level_required": t.permission_level_required,
                    "status": t.status,
                    "failure_reason": t.failure_reason,
                }
                for t in tasks
            ],
        }


def run_recursive_goal_loop(
    goal: str,
    max_iterations: int = 3,
    min_score: float = 0.80,
) -> dict[str, Any]:
    """
    Execute a bounded Plan -> Execute -> Critique -> Self-Prompt loop for a goal.
    Never bypasses Level 2 EXTERNAL_APPROVAL gates.
    """
    t0 = time.perf_counter()
    bounded_iters = max(1, min(int(max_iterations), 5))
    objective_id = orchestrator.ingest_objective(goal, description="Recursive Goal-Seeking Loop")

    trace: list[dict[str, Any]] = []
    awaiting_approval: list[int] = []
    lessons: list[str] = []
    iterations_run = 0
    best_score = 0.0

    for idx in range(1, bounded_iters + 1):
        res = orchestrator.execute_next_task()
        if not res.get("ok") and res.get("message") == "No queued tasks.":
            break

        iterations_run += 1
        task_id = res.get("task_id")
        status = res.get("status")

        if status == "requires_approval":
            if isinstance(task_id, int):
                awaiting_approval.append(task_id)
            trace.append({
                "iteration": idx,
                "task_id": task_id,
                "status": "requires_approval",
                "critique": {"passed": True, "score": 1.0, "issues": []},
            })
            lessons.append(f"Task #{task_id} paused at Level 2 approval gate as required.")
            continue

        critique = critique_step_output(goal, f"Task #{task_id}", res.get("result"), min_score=min_score)
        best_score = max(best_score, critique["score"])
        trace.append({
            "iteration": idx,
            "task_id": task_id,
            "status": status,
            "critique": critique,
        })

        if not critique["passed"] and idx < bounded_iters:
            refined = build_refined_prompt(goal, f"Task #{task_id}", critique["issues"], idx + 1)
            new_tid = _queue_refinement_task(objective_id, f"Refine: {goal}", refined)
            lessons.append(f"Queued self-prompted refinement Task #{new_tid}: {'; '.join(critique['issues'])}")

    final_status = "awaiting_approval" if awaiting_approval else ("completed" if best_score >= min_score else "partial")
    _finalize_objective_status(objective_id, final_status)

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
    summary = {
        "ok": True,
        "objective_id": objective_id,
        "goal": goal,
        "status": final_status,
        "iterations_run": iterations_run,
        "final_score": best_score,
        "awaiting_approval_task_ids": awaiting_approval,
        "lessons": lessons,
        "trace": trace,
        "elapsed_ms": elapsed_ms,
    }
    _append_jsonl(SYNERGY_LOG, {"event": "recursive_goal_loop", "objective_id": objective_id, "status": final_status, "score": best_score, "elapsed_ms": elapsed_ms})
    return summary
