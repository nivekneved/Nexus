"""System Provider & Deliverability Router — keeps server.py modular."""
from __future__ import annotations

from typing import Any
from fastapi import APIRouter

from nexus.core.env_providers import get_configured_providers, validate_all_providers
from nexus.core.email_guard import get_email_health_stats, sanitize_mau_db_emails

router = APIRouter(tags=["system_providers"])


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
