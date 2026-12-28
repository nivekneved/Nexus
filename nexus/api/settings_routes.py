"""
Settings & API Keys Workspace Router (/api/system/settings & /api/system/preflight).
Never returns raw secret values; uses atomic quoted .env writes and owner RBAC.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from nexus.core.env_settings import get_settings_payload, save_settings_updates
from nexus.core.preflight import run_preflight_checks
from nexus.core.rbac import require_role
from nexus.core.tenant_config import load_tenant_config, save_tenant_config

router = APIRouter(tags=["settings"])


class SettingsSaveReq(BaseModel):
    updates: dict[str, str] = Field(default_factory=dict)
    clear_keys: list[str] = Field(default_factory=list)
    tenant: dict[str, Any] | None = None


@router.get("/api/system/preflight")
def api_get_preflight() -> dict[str, Any]:
    """Return live first-run preflight checklist, software download links, and key guides."""
    return run_preflight_checks()


@router.get("/api/system/settings")
def api_get_settings() -> dict[str, Any]:
    """Return masked .env settings schema and active tenant configuration."""
    payload = get_settings_payload()
    payload["tenant"] = load_tenant_config()
    return payload


@router.post("/api/system/settings")
def api_save_settings(
    req: SettingsSaveReq,
    _role: str = Depends(require_role("owner")),
) -> dict[str, Any]:
    """Validate and persist .env keys/tokens and optional tenant config."""
    res = save_settings_updates(req.updates, req.clear_keys)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail="; ".join(res.get("errors") or ["Invalid settings"]))
    if req.tenant is not None:
        save_tenant_config(req.tenant)
    payload = get_settings_payload()
    payload["tenant"] = load_tenant_config()
    payload["updated_keys"] = res.get("updated_keys", [])
    return payload
