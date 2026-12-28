"""
Tenant Configuration Loader for aiDeven
---------------------------------------
Externalizes all issuer branding, logos, contact info, and primary settlement
details into `aiCodes/tenant_config.json` so the platform can be rebranded
for a buyer or new tenant without editing source code.
"""
from __future__ import annotations
import logging

import json
import threading
from typing import Any

from nexus.core.db_path import ROOT_DIR

TENANT_CONFIG_PATH = ROOT_DIR / "tenant_config.json"
_LOCK = threading.Lock()

_DEFAULT_CONFIG: dict[str, Any] = {
    "primary_issuer": "default",
    "brand": {
        "app_name": "aiDeven",
        "brand_title": "BUSINESS COMMAND",
        "brand_tag": "LOCAL",
        "operator_name": "",
        "operator_title": "Director",
    },
    "issuers": {
        "default": {
            "name": "Your Company",
            "tagline": "",
            "sub": "",
            "contact": "",
            "logo": "",
            "logo_file": "",
        }
    },
    "settlement": {
        "bank_name": "",
        "account_holder": "",
        "account_number": "",
        "swift": "",
        "juice_phone": "",
        "currency": "MUR",
    },
}


def load_tenant_config() -> dict[str, Any]:
    """Read tenant_config.json safely, falling back to neutral blank defaults."""
    with _LOCK:
        if TENANT_CONFIG_PATH.is_file():
            try:
                data = json.loads(TENANT_CONFIG_PATH.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
            except Exception as _exc:
                logging.getLogger(__name__).debug("%s", _exc)
        return json.loads(json.dumps(_DEFAULT_CONFIG))


def save_tenant_config(payload: dict[str, Any]) -> dict[str, Any]:
    """Persist updated tenant_config.json atomically."""
    with _LOCK:
        if TENANT_CONFIG_PATH.is_file():
            try:
                current = json.loads(TENANT_CONFIG_PATH.read_text(encoding="utf-8"))
            except Exception:
                current = json.loads(json.dumps(_DEFAULT_CONFIG))
        else:
            current = json.loads(json.dumps(_DEFAULT_CONFIG))
        for k in ("primary_issuer", "brand", "issuers", "settlement"):
            if k in payload and payload[k] is not None:
                current[k] = payload[k]
        TENANT_CONFIG_PATH.write_text(json.dumps(current, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"ok": True, "config": current}


def get_primary_issuer() -> dict[str, Any]:
    """Return the active primary issuer dictionary."""
    cfg = load_tenant_config()
    key = cfg.get("primary_issuer") or "default"
    issuers = cfg.get("issuers") or {}
    return issuers.get(key) or next(iter(issuers.values()), _DEFAULT_CONFIG["issuers"]["default"])


def get_operator_name() -> str:
    """Return configured operator display name (empty string when unset)."""
    brand = load_tenant_config().get("brand") or {}
    return str(brand.get("operator_name") or "").strip()


def get_juice_phone() -> str:
    """Return configured mobile settlement phone (empty string when unset)."""
    settlement = load_tenant_config().get("settlement") or {}
    return str(settlement.get("juice_phone") or "").strip()


def get_settlement_line() -> str:
    """Return the formatted primary settlement string for PDFs and messages."""
    s = load_tenant_config().get("settlement") or {}
    holder = str(s.get("account_holder") or "").strip()
    acc = str(s.get("account_number") or "").strip()
    swift = str(s.get("swift") or "").strip()
    parts = [p for p in (holder, f"Acc {acc}" if acc else "", f"SWIFT {swift}" if swift else "") if p]
    return " · ".join(parts)
