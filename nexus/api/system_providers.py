"""System Provider & Deliverability Router — keeps server.py modular."""
from __future__ import annotations

import os
from typing import Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from nexus.core.env_providers import SUPPORTED_LLM_PROVIDERS, get_configured_providers, validate_all_providers
from nexus.core.email_guard import get_email_health_stats, sanitize_mau_db_emails
from nexus.core.llm_router import probe_llm_provider_health
from nexus.core.ops_readiness import check_env_readiness
from nexus.data.billing_ops import get_cashflow_reconciliation_report

router = APIRouter(tags=["system_providers"])


@router.get("/api/system/readiness")
def api_system_readiness() -> dict[str, Any]:
    """Return safe pre-flight environment readiness diagnostics (no secrets exposed)."""
    return check_env_readiness()


@router.get("/api/system/llm-health")
def api_system_llm_health() -> dict[str, Any]:
    """Probe local Ollama / configured LLM provider health on demand."""
    return probe_llm_provider_health()


@router.get("/api/system/reconciliation")
def api_system_reconciliation() -> dict[str, Any]:
    """Return ledger vs invoices cashflow reconciliation summary."""
    return get_cashflow_reconciliation_report()


class AiModeReq(BaseModel):
    local_only: bool = True
    active_provider: str = "ollama"


@router.get("/api/system/ai-mode")
def api_get_ai_mode() -> dict[str, Any]:
    """Return active AI routing mode (local-only Ollama vs cloud provider)."""
    local_only = os.getenv("AIDEVEN_SOVEREIGN_LOCAL_ONLY", "").strip().lower() in ("1", "true", "yes")
    active = (os.getenv("AIDEVEN_ACTIVE_PROVIDER") or "ollama").strip().lower()
    return {
        "ok": True,
        "local_only": local_only,
        "active_provider": "ollama" if local_only else active,
        "supported_providers": list(SUPPORTED_LLM_PROVIDERS),
    }


@router.post("/api/system/ai-mode")
def api_set_ai_mode(req: AiModeReq) -> dict[str, Any]:
    """Switch runtime between local-only Ollama and any supported online AI provider."""
    provider = (req.active_provider or "ollama").strip().lower()
    if provider not in SUPPORTED_LLM_PROVIDERS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported provider '{provider}'. Choose one of: {', '.join(SUPPORTED_LLM_PROVIDERS)}",
        )
    os.environ["AIDEVEN_SOVEREIGN_LOCAL_ONLY"] = "true" if req.local_only else "false"
    os.environ["AIDEVEN_ACTIVE_PROVIDER"] = "ollama" if req.local_only else provider
    return api_get_ai_mode()


@router.get("/api/system/providers")
def api_system_providers() -> dict[str, Any]:
    """Return configured status for all LLM, messaging (including Baileys), and platform keys in .env."""
    return get_configured_providers()


@router.get("/api/system/providers/validate")
def api_validate_system_providers() -> dict[str, Any]:
    """On-demand live validation of all configured API keys, balances, and SMTP accounts."""
    return validate_all_providers()


@router.get("/api/system/email-health")
def api_system_email_health() -> dict[str, Any]:
    """Return live email hygiene & suppression counts from mau.db."""
    return get_email_health_stats()


@router.post("/api/system/email-sanitize")
def api_system_email_sanitize() -> dict[str, Any]:
    """Clean malformed emails and quarantine synthetic rows in mau.db."""
    return sanitize_mau_db_emails()
