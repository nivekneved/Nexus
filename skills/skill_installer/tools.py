"""Skill 15: skill_installer — Dynamic Online Skill Downloader & Plugin Auto-Register."""

from __future__ import annotations

import importlib
import json
import shutil
import zipfile
from pathlib import Path
from typing import Any

import httpx

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
SKILLS_DIR = ROOT_DIR / "skills"


def list_online_skill_catalog() -> dict[str, Any]:
    """Return a curated catalog of downloadable online skill modules for enterprise automation."""
    catalog = [
        {
            "id": "financial_invoice_pack",
            "name": "Mauritius Invoice & MRA VAT PDF Generator",
            "category": "Finance & Compliance",
            "description": "Generate official Mauritian MRA-compliant VAT invoices, MCB Juice payment links, and PDF receipts.",
            "download_url": "https://raw.githubusercontent.com/deven-repo/skills/main/financial_invoice_pack.zip",
        },
        {
            "id": "deep_linkedin_scraper",
            "name": "Public LinkedIn Executive Role Finder",
            "category": "OSINT & Lead Gen",
            "description": "Scrape public company LinkedIn executive profiles and extract verified decision-maker roles.",
            "download_url": "https://raw.githubusercontent.com/deven-repo/skills/main/deep_linkedin_scraper.zip",
        },
        {
            "id": "whatsapp_broadcast_engine",
            "name": "WhatsApp Business Automated API Gateway",
            "category": "Outreach & Automation",
            "description": "Send batched WhatsApp notification templates and flight/booking confirmations.",
            "download_url": "https://raw.githubusercontent.com/deven-repo/skills/main/whatsapp_broadcast_engine.zip",
        },
        {
            "id": "dpa2017_security_auditor",
            "name": "Mauritius DPA 2017 & GDPR Privacy Auditor",
            "category": "Advisory & Risk",
            "description": "Automated security audit checking HTTPS, HSTS, DMARC, RLS policies, and privacy disclosures.",
            "download_url": "https://raw.githubusercontent.com/deven-repo/skills/main/dpa2017_security_auditor.zip",
        },
    ]
    return {"ok": True, "count": len(catalog), "catalog": catalog}


def install_skill_from_zip(zip_path: str, skill_name: str = "") -> dict[str, Any]:
    """Install a new skill module locally from a .zip file archive containing SKILL.md and tools.py."""
    zp = Path(zip_path)
    if not zp.exists():
        return {"ok": False, "error": f"Zip file not found: {zip_path}"}

    target_name = skill_name.strip() or zp.stem.replace(" ", "_").lower()
    target_dir = SKILLS_DIR / target_name
    target_dir.mkdir(parents=True, exist_ok=True)

    try:
        with zipfile.ZipFile(str(zp), "r") as zf:
            zf.extractall(str(target_dir))

        # Check that SKILL.md or tools.py exists
        has_tools = (target_dir / "tools.py").exists() or any(target_dir.rglob("tools.py"))
        return {
            "ok": True,
            "skill_name": target_name,
            "installed_path": str(target_dir),
            "has_tools": has_tools,
            "message": f"Successfully installed skill '{target_name}' into {target_dir.name}/",
        }
    except Exception as exc:
        return {"ok": False, "error": f"Extraction failed: {exc}"}


def install_skill_from_url(url: str, skill_name: str = "") -> dict[str, Any]:
    """Download and install a new skill module online from any web URL (.zip archive)."""
    if not url or not url.startswith("http"):
        return {"ok": False, "error": "Invalid URL provided"}

    target_name = skill_name.strip() or url.split("/")[-1].replace(".zip", "").replace("-", "_").lower()
    temp_zip = SKILLS_DIR / f"_temp_{int(importlib.import_module('time').time())}.zip"

    try:
        with httpx.Client(timeout=15.0, follow_redirects=True, headers={"User-Agent": "aiDeven-SkillInstaller/1.0"}) as client:
            r = client.get(url)
            if r.status_code != 200:
                return {"ok": False, "error": f"Failed to download skill package (HTTP {r.status_code})"}
            temp_zip.write_bytes(r.content)

        res = install_skill_from_zip(str(temp_zip), skill_name=target_name)
        if temp_zip.exists():
            temp_zip.unlink()
        return res
    except Exception as exc:
        if temp_zip.exists():
            temp_zip.unlink()
        return {"ok": False, "error": f"Online skill download failed: {exc}"}


TOOLS = {
    "list_online_skill_catalog": list_online_skill_catalog,
    "install_skill_from_zip": install_skill_from_zip,
    "install_skill_from_url": install_skill_from_url,
}
