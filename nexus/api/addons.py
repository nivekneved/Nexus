"""
Addon Registry & Toggle API Router (/api/addons/*).
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from nexus.core.addon_loader import discover_addons, set_addon_enabled

router = APIRouter(prefix="/api/addons", tags=["addons"])


class AddonToggleReq(BaseModel):
    enabled: bool


@router.get("/list")
def api_list_addons() -> dict[str, Any]:
    """List all discovered pluggable addons and their enabled state."""
    addons = discover_addons()
    return {"ok": True, "count": len(addons), "addons": addons}


@router.post("/{addon_id}/toggle")
def api_toggle_addon(addon_id: str, req: AddonToggleReq) -> dict[str, Any]:
    """Toggle an addon's enabled flag in its addon.json manifest."""
    return set_addon_enabled(addon_id, req.enabled)
