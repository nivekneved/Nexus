"""
Assignable SLA Contracts & MRR Tracker Router (/api/addons/sla_contracts/*).
"""
from __future__ import annotations

from contextlib import closing
import sqlite3
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from addons.sla_contracts.tools import generate_assignable_sla_contract
from nexus.core.db_path import get_mau_db_path

router = APIRouter(prefix="/api/addons/sla_contracts", tags=["sla_contracts"])


def _ensure_sla_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sla_contracts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_name TEXT NOT NULL,
            platform_name TEXT NOT NULL,
            monthly_fee_mur REAL NOT NULL,
            term_months INTEGER DEFAULT 12,
            assignable INTEGER DEFAULT 1,
            contract_path TEXT DEFAULT '',
            status TEXT DEFAULT 'active',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()


class SlaCreateReq(BaseModel):
    client_name: str = Field(min_length=2)
    platform_name: str = Field(min_length=2)
    monthly_fee_mur: float = Field(default=4500.0, gt=0)
    term_months: int = Field(default=12, ge=1, le=60)


@router.get("/summary")
def api_sla_summary() -> dict[str, Any]:
    """Return contracted assignable MRR alongside products_catalog retainer baseline."""
    db_path = get_mau_db_path()
    contracts: list[dict[str, Any]] = []
    catalog_mrr = 0.0
    if db_path.exists():
        with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
            conn.row_factory = sqlite3.Row
            _ensure_sla_table(conn)
            contracts = [dict(r) for r in conn.execute("SELECT * FROM sla_contracts ORDER BY id DESC").fetchall()]
            catalog_mrr = float(
                conn.execute("SELECT COALESCE(SUM(retainer_mur), 0) FROM products_catalog").fetchone()[0] or 0
            )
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
    db_path = get_mau_db_path()
    with closing(sqlite3.connect(str(db_path), timeout=5.0)) as conn:
        _ensure_sla_table(conn)
        conn.execute(
            "INSERT INTO sla_contracts (client_name, platform_name, monthly_fee_mur, term_months, assignable, contract_path, status) "
            "VALUES (?, ?, ?, ?, 1, ?, 'active')",
            (res["client_name"], res["platform_name"], res["monthly_fee_mur"], res["term_months"], res["contract_path"]),
        )
        conn.commit()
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
