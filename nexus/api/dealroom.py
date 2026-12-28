"""API routes for Commercial Deal Room offers (HTTP layer only)."""

from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from copilot.runtime import run_tool
from nexus.data import dealroom_repo

router = APIRouter(prefix="/api/dealroom", tags=["dealroom"])


class DealRoomOfferReq(BaseModel):
    id: int = 0
    asset_name: str
    client_name: str = "Enterprise Client"
    vertical: str = "travel_dmc"
    setup_fee_mur: int = 85000
    retainer_mur: int = 25000
    buyout_mur: int = 2500000
    pitch_en: str = ""
    pitch_fr: str = ""
    demo_script: str = ""


@router.get("/list")
def list_deal_room_offers() -> dict[str, Any]:
    """Fetch all saved Commercial Deal Room offers."""
    rows = dealroom_repo.list_dealroom_offers()
    return {"ok": True, "count": len(rows), "offers": rows}


@router.post("/save")
def save_deal_room_offer(req: DealRoomOfferReq) -> dict[str, Any]:
    """Create or update a Commercial Deal Room offer record."""
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")
    pitch_en = req.pitch_en.strip()
    pitch_fr = req.pitch_fr.strip()
    demo = req.demo_script.strip()

    if not pitch_en or not pitch_fr:
        generated = run_tool(
            "ip_packager",
            "generate_deal_room",
            asset_name=req.asset_name,
            vertical=req.vertical,
        )["result"]
        pitch_en = pitch_en or generated.get("proposal_en", f"14-Day Turnkey Deployment for {req.client_name}")
        pitch_fr = pitch_fr or generated.get("proposal_fr", f"Déploiement Clé en Main sous 14 jours pour {req.client_name}")
        demo = demo or generated.get("demo_script", "")

    offer_id = dealroom_repo.save_dealroom_offer(
        offer_id=req.id,
        asset_name=req.asset_name,
        client_name=req.client_name,
        vertical=req.vertical,
        setup_fee_mur=req.setup_fee_mur,
        retainer_mur=req.retainer_mur,
        buyout_mur=req.buyout_mur,
        pitch_en=pitch_en,
        pitch_fr=pitch_fr,
        demo_script=demo,
        timestamp=now_str,
    )
    return {"ok": True, "id": offer_id, "asset_name": req.asset_name, "client_name": req.client_name}


@router.delete("/{offer_id}")
def delete_deal_room_offer(offer_id: int) -> dict[str, Any]:
    """Delete a Commercial Deal Room offer by ID."""
    dealroom_repo.delete_dealroom_offer(offer_id)
    return {"ok": True, "id": offer_id, "deleted": True}
