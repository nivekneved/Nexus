"""
Tenant Config & DPA 2017 Clean-Room Handover API Router.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from nexus.core.dpa_sanitizer import create_dpa_clean_handover_db
from nexus.core.tenant_config import load_tenant_config, save_tenant_config

router = APIRouter(tags=["tenant"])


class TenantConfigUpdateReq(BaseModel):
    primary_issuer: str | None = None
    issuers: dict[str, Any] | None = None
    settlement: dict[str, Any] | None = None


@router.get("/api/tenant/config")
def api_get_tenant_config() -> dict[str, Any]:
    """Return active tenant branding, issuers, and settlement configuration."""
    return {"ok": True, "config": load_tenant_config()}


@router.post("/api/tenant/config")
def api_update_tenant_config(req: TenantConfigUpdateReq) -> dict[str, Any]:
    """Persist updated tenant branding or settlement details into tenant_config.json."""
    return save_tenant_config(req.model_dump(exclude_none=True))


@router.post("/api/dpa/clean-export")
def api_dpa_clean_export() -> dict[str, Any]:
    """Generate a DPA 2017 sanitized clean-room handover database."""
    return create_dpa_clean_handover_db()
