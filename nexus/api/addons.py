"""
Addon Registry & Toggle API Router (/api/addons/*).
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from fastapi.responses import Response
from pydantic import BaseModel

from nexus.core.addon_loader import (
    discover_addons,
    get_addon_help_entries,
    get_addon_ui_js,
    set_addon_enabled,
)

router = APIRouter(prefix="/api/addons", tags=["addons"])


class AddonToggleReq(BaseModel):
    enabled: bool


@router.get("/list")
def api_list_addons() -> dict[str, Any]:
    """List all discovered pluggable addons and their enabled state."""
    addons = discover_addons()
    return {"ok": True, "count": len(addons), "addons": addons}


@router.get("/help")
def api_addon_help() -> dict[str, Any]:
    """Return merged help.json entries from all enabled addons."""
    return get_addon_help_entries()


@router.get("/{addon_id}/ui.js")
def api_addon_ui_js(addon_id: str) -> Response:
    """Serve an enabled addon's self-contained ui.js script."""
    content = get_addon_ui_js(addon_id)
    if content is None:
        return Response(content="// addon ui.js not found or disabled\n", status_code=404, media_type="application/javascript")
    return Response(content=content, media_type="application/javascript")


@router.post("/{addon_id}/toggle")
def api_toggle_addon(addon_id: str, req: AddonToggleReq) -> dict[str, Any]:
    """Toggle an addon's enabled flag in its addon.json manifest."""
    return set_addon_enabled(addon_id, req.enabled)
