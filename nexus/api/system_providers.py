"""System Provider & Deliverability Router — keeps server.py modular."""
from __future__ import annotations

import os
from pathlib import Path
import time
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from nexus.core.db_path import ROOT_DIR
from nexus.core.email_guard import get_email_health_stats, sanitize_mau_db_emails
from nexus.core.env_providers import SUPPORTED_LLM_PROVIDERS, get_configured_providers, validate_all_providers
from nexus.core.llm_router import chat_with_fallback, probe_llm_provider_health
from nexus.core.ops_readiness import check_env_readiness
from nexus.core.rbac import require_role
from nexus.core.usb_crypto import export_encrypted_usb_bundle
from nexus.data.billing_ops import generate_recurring_sla_invoices, get_cashflow_reconciliation_report

router = APIRouter(tags=["system_providers"])


@router.get("/api/system/readiness")
def api_system_readiness() -> dict[str, Any]:
    """Return safe pre-flight environment readiness diagnostics (no secrets exposed)."""
    return check_env_readiness()


@router.get("/api/system/llm-health")
def api_system_llm_health() -> dict[str, Any]:
    """Probe local Ollama / configured LLM provider health on demand."""
    return probe_llm_provider_health()


class LlmFallbackChatReq(BaseModel):
    prompt: str = Field(min_length=1)
    provider_order: list[str] = Field(default_factory=lambda: ["ollama", "gemini", "openai", "anthropic"])
    system: str = ""


@router.post("/api/system/llm-chat-fallback")
def api_system_llm_chat_fallback(req: LlmFallbackChatReq) -> dict[str, Any]:
    """Run deterministic multi-provider chat fallback honoring local-only mode."""
    return chat_with_fallback(prompt=req.prompt, provider_order=req.provider_order, system=req.system)


@router.get("/api/system/reconciliation")
def api_system_reconciliation() -> dict[str, Any]:
    """Return ledger vs invoices cashflow reconciliation summary."""
    return get_cashflow_reconciliation_report()


class SlaInvoicesGenerateReq(BaseModel):
    billing_date: str = ""
    dry_run: bool = True


@router.post("/api/system/sla-invoices/generate")
def api_system_generate_sla_invoices(
    req: SlaInvoicesGenerateReq,
    _role: str = Depends(require_role("owner")),
) -> dict[str, Any]:
    """Generate idempotent draft invoices from active SLA contracts (dry_run=True by default)."""
    return generate_recurring_sla_invoices(billing_date=req.billing_date, dry_run=req.dry_run)


class UsbEncryptedExportReq(BaseModel):
    passphrase: str = Field(min_length=8)
    filename: str = ""


@router.post("/api/system/usb-export-encrypted")
def api_system_usb_export_encrypted(
    req: UsbEncryptedExportReq,
    _role: str = Depends(require_role("owner")),
) -> dict[str, Any]:
    """Export an encrypted .aidev.enc backup bundle into backups/ (owner RBAC required)."""
    safe_name = Path(req.filename or f"aideven_backup_{time.strftime('%Y%m%d_%H%M%S')}.aidev.enc").name
    if not safe_name.endswith(".aidev.enc"):
        safe_name = f"{safe_name}.aidev.enc"
    dest = ROOT_DIR / "backups" / safe_name
    res = export_encrypted_usb_bundle(passphrase=req.passphrase, dest_path=dest)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error") or "Encrypted export failed")
    return res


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
