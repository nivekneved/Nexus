"""Skill 15: skill_installer — Dynamic Online Skill Downloader & Plugin Auto-Register."""

from __future__ import annotations

import ipaddress
import re
import socket
import time
import urllib.parse
import zipfile
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
SKILLS_DIR = ROOT_DIR / "skills"
_MAX_ZIP_BYTES = 10 * 1024 * 1024  # 10 MB hard cap

def _sanitize_skill_name(raw_name: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9_-]", "_", (raw_name or "").strip()).strip("_").lower()
    if not clean or clean in (".", ".."):
        raise ValueError("Invalid skill name")
    return clean[:64]

def _is_safe_public_https_url(url: str) -> bool:
    parsed = urllib.parse.urlparse(url or "")
    if parsed.scheme.lower() != "https" or not parsed.hostname:
        return False
    host = parsed.hostname.lower()
    if host in ("localhost", "127.0.0.1", "::1"):
        return False
    try:
        infos = socket.getaddrinfo(host, None)
        for info in infos:
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return False
    except Exception:
        return False
    return True

def _safe_extract_zip(zf: zipfile.ZipFile, dest_dir: Path) -> None:
    dest_root = dest_dir.resolve()
    total_uncompressed = 0
    for member in zf.infolist():
        member_path = (dest_root / member.filename).resolve()
        if dest_root not in member_path.parents and member_path != dest_root:
            raise ValueError(f"Blocked Zip Slip entry: {member.filename}")
        total_uncompressed += max(0, member.file_size)
        if total_uncompressed > _MAX_ZIP_BYTES:
            raise ValueError("Zip archive exceeds 10 MB safety limit")
    zf.extractall(str(dest_root))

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
    if zp.stat().st_size > _MAX_ZIP_BYTES:
        return {"ok": False, "error": "Zip archive exceeds 10 MB safety limit"}

    try:
        target_name = _sanitize_skill_name(skill_name or zp.stem)
        target_dir = (SKILLS_DIR / target_name).resolve()
        if target_dir.parent != SKILLS_DIR.resolve():
            return {"ok": False, "error": "Invalid target skill directory"}
        target_dir.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(str(zp), "r") as zf:
            _safe_extract_zip(zf, target_dir)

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
    """Download and install a new skill module online from a public HTTPS URL (.zip archive)."""
    if not _is_safe_public_https_url(url):
        return {"ok": False, "error": "Blocked URL: only public HTTPS skill URLs are permitted"}

    try:
        import httpx
        target_name = _sanitize_skill_name(skill_name or url.split("/")[-1].replace(".zip", ""))
        temp_zip = SKILLS_DIR / f"_temp_{int(time.time())}.zip"
    except Exception as exc:
        return {"ok": False, "error": f"Invalid skill name: {exc}"}

    try:
        with httpx.Client(timeout=15.0, follow_redirects=False, headers={"User-Agent": "aiDeven-SkillInstaller/1.0"}) as client:
            r = client.get(url)
            if r.status_code != 200:
                return {"ok": False, "error": f"Failed to download skill package (HTTP {r.status_code})"}
            if len(r.content) > _MAX_ZIP_BYTES:
                return {"ok": False, "error": "Downloaded skill archive exceeds 10 MB safety limit"}
            temp_zip.write_bytes(r.content)

        res = install_skill_from_zip(str(temp_zip), skill_name=target_name)
        return res
    except Exception as exc:
        return {"ok": False, "error": f"Online skill download failed: {exc}"}
    finally:
        if temp_zip.exists():
            temp_zip.unlink()

TOOLS = {
    "list_online_skill_catalog": list_online_skill_catalog,
    "install_skill_from_zip": install_skill_from_zip,
    "install_skill_from_url": install_skill_from_url,
}
