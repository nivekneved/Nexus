"""
Assignable Monthly SLA Contract Generator Tools.
"""
from __future__ import annotations

from pathlib import Path
import re
import time
from typing import Any

from nexus.core.db_path import ROOT_DIR
from nexus.core.tenant_config import get_primary_issuer, get_settlement_line


def generate_assignable_sla_contract(
    client_name: str,
    platform_name: str,
    monthly_fee_mur: float = 4500.0,
    term_months: int = 12,
) -> dict[str, Any]:
    """Generate a Mauritius-law assignable Monthly SLA Retainer Agreement (Markdown + PDF)."""
    clean_client = (client_name or "").strip()
    clean_platform = (platform_name or "").strip()
    issuer = get_primary_issuer()
    settlement = get_settlement_line()
    slug = re.sub(r"[^a-z0-9]+", "_", clean_client.lower()).strip("_")[:40] or "client"
    out_dir = ROOT_DIR / "output" / "contracts"
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / f"SLA_{slug}_{time.strftime('%Y%m%d')}.md"

    md = f"""# ASSIGNABLE MONTHLY SLA & MAINTENANCE AGREEMENT

**Date:** {time.strftime('%Y-%m-%d')}
**Service Provider:** {issuer.get('name', 'Service Provider')} — {issuer.get('tagline', '')} ({issuer.get('sub', '')})
**Client:** {clean_client}
**Covered Platform:** {clean_platform}

## 1. Scope & Service Level (99.5% Target Uptime)
- Continuous HTTP uptime monitoring, DNS/MX/SPF/DMARC email deliverability checks, and signed maintenance switch control.
- Monthly Proof-of-Work telemetry report and priority security patching.

## 2. Monthly Retainer Fee & Settlement
- **Monthly SLA Fee:** Rs {float(monthly_fee_mur):,.2f} MUR / month (Term: {int(term_months)} months, auto-renewing).
- **Settlement:** {settlement}.

## 3. Assignment & Transferability (Key-Person Independence)
This Agreement and all rights, obligations, and recurring service fees hereunder are **freely assignable** by the Service Provider to any successor entity, acquirer, or affiliate upon written notice to the Client, without requiring contract renegotiation.

## 4. Data Protection (Mauritius DPA 2017)
Both parties comply with the Mauritius Data Protection Act 2017. Client retains full ownership of its source repository and business database.
"""
    md_path.write_text(md, encoding="utf-8")
    return {
        "ok": True,
        "client_name": clean_client,
        "platform_name": clean_platform,
        "monthly_fee_mur": float(monthly_fee_mur),
        "term_months": int(term_months),
        "assignable": True,
        "contract_path": f"/output/contracts/{md_path.name}",
    }


TOOLS = {"generate_assignable_sla_contract": generate_assignable_sla_contract}
