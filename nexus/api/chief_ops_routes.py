"""API Router exposing the 10 Chief-of-Staff operational & engineering functions."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from nexus.core import chief_ops

router = APIRouter(prefix="/api/chief", tags=["chief-ops"])


@router.get("/regression-gate")
def api_regression_gate() -> dict[str, Any]:
    return chief_ops.verify_zero_regression_gate()


@router.get("/file-caps")
def api_file_caps(max_lines: int = 700) -> dict[str, Any]:
    return chief_ops.detect_stale_files_over_cap(max_lines=max_lines)


@router.get("/sql-leaks")
def api_sql_leaks() -> dict[str, Any]:
    return chief_ops.scan_api_sql_leaks()


@router.get("/white-label-audit")
def api_white_label_audit() -> dict[str, Any]:
    return chief_ops.audit_white_label_readiness()


@router.get("/receivables")
def api_receivables() -> dict[str, Any]:
    return chief_ops.reconcile_receivables_and_overdue()


@router.get("/sla-health")
def api_sla_health() -> dict[str, Any]:
    return chief_ops.check_client_sla_and_dns_health()


@router.get("/cashflow-brief")
def api_cashflow_brief() -> dict[str, Any]:
    return chief_ops.generate_daily_cashflow_brief()


@router.get("/secret-hygiene")
def api_secret_hygiene() -> dict[str, Any]:
    return chief_ops.verify_dpa_and_secret_hygiene()


@router.get("/pre-outreach-check")
def api_pre_outreach_check(target: str) -> dict[str, Any]:
    return chief_ops.run_pre_outreach_safety_check(target)


@router.get("/morning-plan")
def api_morning_plan() -> dict[str, Any]:
    return chief_ops.build_morning_execution_plan()


@router.get("/scorecard")
def api_platform_scorecard() -> dict[str, Any]:
    return chief_ops.get_platform_scorecard()


@router.post("/products/live-sync")
def api_products_live_sync() -> dict[str, Any]:
    from nexus.core.product_live_sync import sync_all_products_with_env
    return sync_all_products_with_env()


@router.post("/products/{product_id}/diagnose")
def api_product_diagnose(product_id: str) -> dict[str, Any]:
    from nexus.core.product_live_sync import diagnose_single_product
    return diagnose_single_product(product_id)
