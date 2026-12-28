"""
Tenant Configuration Loader for aiDeven
---------------------------------------
Externalizes all issuer branding, logos, contact info, and primary settlement
details into `aiCodes/tenant_config.json` so the platform can be rebranded
for a buyer or new tenant without editing source code.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from nexus.core.db_path import ROOT_DIR

TENANT_CONFIG_PATH = ROOT_DIR / "tenant_config.json"
_LOCK = threading.Lock()

_DEFAULT_CONFIG: dict[str, Any] = {
    "primary_issuer": "devenweb",
    "brand": {
        "app_name": "aiDeven",
        "brand_title": "AIDEVEN COMMAND",
        "brand_tag": "MU",
        "operator_name": "Karuna Deven Pawaray",
        "operator_title": "Technical Director",
    },
    "issuers": {
        "devenweb": {
            "name": "DevenWeb",
            "tagline": "Innovative Business Solutions",
            "sub": "Arsenal Branch Rd, Pamplemousses, Mauritius",
            "contact": "+230 58 16 94 20 · kevinadlib@gmail.com · devenweb.business.site",
            "logo": "/output/brand/devenweb_logo.jpg",
            "logo_file": "devenweb_logo.jpg",
        }
    },
    "settlement": {
        "bank_name": "MCB",
        "account_holder": "Pamela Pawaray",
        "account_number": "000450431134",
        "swift": "MCBLMUMU",
        "juice_phone": "+23058169420",
        "currency": "MUR",
    },
}


def load_tenant_config() -> dict[str, Any]:
    """Read tenant_config.json safely, falling back to defaults."""
    with _LOCK:
        if TENANT_CONFIG_PATH.is_file():
            try:
                data = json.loads(TENANT_CONFIG_PATH.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
        return dict(_DEFAULT_CONFIG)


def save_tenant_config(payload: dict[str, Any]) -> dict[str, Any]:
    """Persist updated tenant_config.json."""
    with _LOCK:
        current = load_tenant_config() if False else (
            json.loads(TENANT_CONFIG_PATH.read_text(encoding="utf-8"))
            if TENANT_CONFIG_PATH.is_file()
            else dict(_DEFAULT_CONFIG)
        )
        for k in ("primary_issuer", "brand", "issuers", "settlement"):
            if k in payload and payload[k] is not None:
                current[k] = payload[k]
        TENANT_CONFIG_PATH.write_text(json.dumps(current, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"ok": True, "config": current}


def get_primary_issuer() -> dict[str, Any]:
    """Return the active primary issuer dictionary."""
    cfg = load_tenant_config()
    key = cfg.get("primary_issuer") or "devenweb"
    issuers = cfg.get("issuers") or {}
    return issuers.get(key) or next(iter(issuers.values()), _DEFAULT_CONFIG["issuers"]["devenweb"])


def get_settlement_line() -> str:
    """Return the formatted primary settlement string for PDFs and messages."""
    s = load_tenant_config().get("settlement") or _DEFAULT_CONFIG["settlement"]
    return f"{s.get('account_holder', '')} · Acc {s.get('account_number', '')} · SWIFT {s.get('swift', '')}"
