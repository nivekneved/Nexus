"""
Tools for Ebooks & Digital IP Hub Addon.
"""
from __future__ import annotations

import os
import time
from typing import Any

from nexus.core.db_path import ROOT_DIR
from nexus.core.tenant_config import get_juice_phone, get_settlement_line

_FOLDER_ALIASES: dict[str, str] = {
    "nine_swallow_nutrition_guide": "nine_swallow_guide",
}


def resolve_ebook_assets(ebook_id: str) -> dict[str, str]:
    """Locate on-disk PDF and sales page HTML under output/products/ebooks/."""
    folder_name = _FOLDER_ALIASES.get(ebook_id, ebook_id)
    ebook_dir = ROOT_DIR / "output" / "products" / "ebooks" / folder_name
    pdf_url = ""
    sales_page_url = ""
    if ebook_dir.is_dir():
        pdfs = sorted(p for p in ebook_dir.glob("*.pdf") if p.name.lower() != "proposal.pdf")
        if not pdfs:
            pdfs = sorted(ebook_dir.glob("*.pdf"))
        if pdfs:
            pdf_url = f"/output/products/ebooks/{folder_name}/{pdfs[0].name}"
        if (ebook_dir / "index.html").is_file():
            sales_page_url = f"/output/products/ebooks/{folder_name}/index.html"
    return {"pdf_url": pdf_url, "sales_page_url": sales_page_url}


def build_ebook_funnel(ebook_title: str, price_usd: float = 15.0) -> dict[str, Any]:
    """Generate a 5-day email sales sequence and tenant-configured checkout links."""
    clean_t = (ebook_title or "").strip()
    price_mur = round(float(price_usd) * 46.0, 2)
    slug = clean_t.lower().replace(" ", "_")
    ref = "".join(ch for ch in clean_t.upper() if ch.isalnum())[:10] or "EBOOK"
    gumroad_user = (os.getenv("GUMROAD_STORE_SLUG") or "").strip()
    gumroad_url = f"https://{gumroad_user}.gumroad.com/l/{slug}" if gumroad_user else ""
    juice_phone = get_juice_phone()
    mcb_juice = f"mcbjuice://pay?phone={juice_phone}&amount={int(price_mur)}&ref={ref}" if (price_mur > 0 and juice_phone) else ""
    return {
        "ok": True,
        "ebook_title": clean_t,
        "price_usd": float(price_usd),
        "price_mur": price_mur,
        "checkout_links": {
            "gumroad": gumroad_url,
            "mcb_juice": mcb_juice,
        },
        "mcb_settlement": get_settlement_line(),
        "email_funnel_5day": [
            {"day": 1, "subject": f"Welcome: Your {clean_t} PDF & Checklist"},
            {"day": 3, "subject": f"How operators apply {clean_t} in 15 minutes"},
            {"day": 5, "subject": f"Final step: Full playbook + instant checkout access"},
        ],
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


TOOLS = {
    "resolve_ebook_assets": resolve_ebook_assets,
    "build_ebook_funnel": build_ebook_funnel,
}
