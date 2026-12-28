"""
Assignable SLA Contracts & MRR Tracker Router (/api/addons/sla_contracts/*).
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from addons.sla_contracts import repo
from addons.sla_contracts.tools import generate_assignable_sla_contract

router = APIRouter(prefix="/api/addons/sla_contracts", tags=["sla_contracts"])


class SlaCreateReq(BaseModel):
    client_name: str = Field(min_length=2)
    platform_name: str = Field(min_length=2)
    monthly_fee_mur: float = Field(default=4500.0, gt=0)
    term_months: int = Field(default=12, ge=1, le=60)


@router.get("/summary")
def api_sla_summary() -> dict[str, Any]:
    """Return contracted assignable MRR alongside products_catalog retainer baseline."""
    contracts, catalog_mrr = repo.get_sla_summary_rows()
    contracted_mrr = round(sum(float(c["monthly_fee_mur"] or 0) for c in contracts if c.get("status") == "active"), 2)
    return {
        "ok": True,
        "contracts_count": len(contracts),
        "contracted_assignable_mrr_mur": contracted_mrr,
        "catalog_baseline_mrr_mur": round(catalog_mrr, 2),
        "effective_mrr_mur": round(max(contracted_mrr, catalog_mrr), 2),
        "contracts": contracts,
    }


@router.post("/generate")
def api_sla_generate(req: SlaCreateReq) -> dict[str, Any]:
    """Generate an assignable Monthly SLA contract and persist it in mau.db."""
    res = generate_assignable_sla_contract(
        client_name=req.client_name,
        platform_name=req.platform_name,
        monthly_fee_mur=req.monthly_fee_mur,
        term_months=req.term_months,
    )
    repo.insert_sla_contract(
        client_name=res["client_name"],
        platform_name=res["platform_name"],
        monthly_fee_mur=res["monthly_fee_mur"],
        term_months=res["term_months"],
        contract_path=res["contract_path"],
    )
    return res


@router.get("/exit-readiness")
def api_sla_exit_readiness() -> dict[str, Any]:
    """Audit active client platforms vs signed assignable SLAs and simulate exit valuation."""
    from nexus.data import sites_repo

    summary = api_sla_summary()
    sites = sites_repo.list_all_sites()
    signed_names = {str(c.get("client_name") or "").lower() for c in summary["contracts"]}
    unsigned_sites = [s for s in sites if str(s.get("name") or "").lower() not in signed_names]
    target_mrr = round(summary["effective_mrr_mur"] + len(unsigned_sites) * 12500.0, 2)
    return {
        "ok": True,
        "current_effective_mrr_mur": summary["effective_mrr_mur"],
        "active_sites_count": len(sites),
        "unsigned_sites_count": len(unsigned_sites),
        "unsigned_sites": [{"slug": s["slug"], "name": s["name"], "domain": s["domain"]} for s in unsigned_sites],
        "target_mrr_if_converted_mur": target_mrr,
        "target_arr_mur": round(target_mrr * 12, 2),
        "exit_valuation_range_mur": [round(target_mrr * 12 * 3.5, 0), round(target_mrr * 12 * 5.5, 0)],
    }


@router.post("/bulk-generate-proposals")
def api_sla_bulk_proposals(monthly_fee_mur: float = 12500.0, term_months: int = 12) -> dict[str, Any]:
    """Generate assignable SLA contract drafts for all active client sites (does not mark as signed)."""
    from nexus.data import sites_repo

    sites = sites_repo.list_all_sites()
    generated: list[dict[str, Any]] = []
    for s in sites:
        res = generate_assignable_sla_contract(
            client_name=s["name"],
            platform_name=f"{s['name']} ({s['domain']})",
            monthly_fee_mur=monthly_fee_mur,
            term_months=term_months,
        )
        generated.append({"slug": s["slug"], "client_name": s["name"], "contract_path": res.get("contract_path", "")})
    return {"ok": True, "generated_count": len(generated), "proposals": generated}
