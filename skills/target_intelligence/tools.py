"""Skill 11: target_intelligence — Target Lock-On (Local DBs + Public Website/DNS MX Enrichment + Sales Angle)."""

from __future__ import annotations

import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

import httpx

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
MAU_DB = ROOT_DIR / "local_ai" / "mau.db"
NEXUS_DATA = ROOT_DIR / "nexus" / "data"

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
MU_PHONE_RE = re.compile(r"(?:\+230[\s\-]?)?[245678]\d{2}[\s\-]?\d{4}")


def _load_json_safe(path: Path) -> Any:
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8-sig", errors="ignore"))
    except Exception:
        return []


def list_warm_leads(query: str = "", limit: int = 25) -> dict[str, Any]:
    """Return warm prospects from local pipeline files that already have real emails on file."""
    q = query.strip().lower()
    seen: set[str] = set()
    out: list[dict[str, Any]] = []

    for fname in ("leads_pipeline.json", "live_leads_sales_pipeline.json"):
        rows = _load_json_safe(NEXUS_DATA / fname)
        if not isinstance(rows, list):
            continue
        for r in rows:
            if not isinstance(r, dict):
                continue
            email = str(r.get("contact_email") or r.get("email") or "").strip()
            company = str(r.get("company") or r.get("legal_name") or "").strip()
            if not company or not email or "@" not in email:
                continue
            if q and q not in company.lower() and q not in email.lower() and q not in str(r.get("sector", "")).lower():
                continue
            key = email.lower()
            if key in seen:
                continue
            seen.add(key)
            out.append({
                "legal_name": company,
                "contact_name": str(r.get("contact_name") or "Director"),
                "contact_email": email,
                "sector": str(r.get("sector") or r.get("niche") or "Mauritius SME"),
                "website": str(r.get("website") or ""),
                "pain_point": str(r.get("pain_point") or ""),
                "status": str(r.get("status") or "ready"),
                "source": fname,
            })
            if len(out) >= max(1, min(int(limit), 50)):
                break
    return {"ok": True, "count": len(out), "prospects": out}


def _check_mx(domain: str) -> tuple[bool, str]:
    try:
        import dns.resolver
        ans = dns.resolver.resolve(domain, "MX", lifetime=4.0)
        hosts = [str(r.exchange).rstrip(".") for r in ans]
        return (True, f"MX verified ({hosts[0]})") if hosts else (False, "No MX records")
    except Exception as exc:
        return False, f"MX lookup unavailable ({type(exc).__name__})"


def lock_on_target(company_name: str, domain: str = "") -> dict[str, Any]:
    """Lock onto a target company: pull all local records (mau.db + CRM + contact history), politely enrich public website & MX, and craft a sales angle."""
    comp = company_name.strip()
    low = comp.lower()
    emails: list[str] = []
    phones: list[str] = []
    domains: list[str] = [domain.strip()] if domain.strip() else []
    district = "Mauritius"
    brn = ""
    contact_name = "Director"
    prior_contacts = 0
    tech_signals: list[str] = []
    website_title = ""

    # 1. Search mau.db
    if MAU_DB.exists():
        with closing(sqlite3.connect(str(MAU_DB))) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT legal_name, brn, vat_no, district, phones, domains FROM entities WHERE lower(legal_name) LIKE ? LIMIT 1;",
                (f"%{low[:40]}%",),
            ).fetchone()
            if row:
                brn = str(row["brn"] or "")
                district = str(row["district"] or "Mauritius")
                if row["phones"]:
                    phones.extend([p.strip() for p in str(row["phones"]).split(",") if p.strip()])
                if row["domains"]:
                    domains.extend([d.strip() for d in str(row["domains"]).split(",") if d.strip()])

    # 2. Search local warm lead files
    for fname in ("leads_pipeline.json", "live_leads_sales_pipeline.json"):
        for r in _load_json_safe(NEXUS_DATA / fname):
            if not isinstance(r, dict):
                continue
            rc = str(r.get("company") or "").lower()
            if rc and (low in rc or rc in low):
                em = str(r.get("contact_email") or "").strip()
                if em and em not in emails:
                    emails.append(em)
                if r.get("contact_name"):
                    contact_name = str(r["contact_name"])
                if r.get("website") and str(r["website"]) not in domains:
                    domains.append(str(r["website"]))

    # 3. Check prior contact history
    hist = _load_json_safe(NEXUS_DATA / "contact_history.json")
    hist_list = hist if isinstance(hist, list) else (list(hist.values()) if isinstance(hist, dict) else [])
    for h in hist_list:
        blob = json.dumps(h, default=str).lower()
        if low[:20] in blob or any(e.lower() in blob for e in emails):
            prior_contacts += 1

    # 4. Polite public website enrichment (if we have a domain)
    clean_domain = ""
    for d in domains:
        cand = re.sub(r"^https?://", "", d).split("/")[0].strip().lower()
        if "." in cand and " " not in cand:
            clean_domain = cand
            break
    if not clean_domain and emails:
        clean_domain = emails[0].split("@", 1)[-1].lower()

    if clean_domain:
        try:
            with httpx.Client(timeout=6.0, follow_redirects=True, headers={"User-Agent": "aiDeven-Executive-Research/1.0"}) as client:
                resp = client.get(f"https://{clean_domain}")
                if resp.status_code == 200:
                    body = resp.text[:60000]
                    tm = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
                    if tm:
                        website_title = re.sub(r"\s+", " ", tm.group(1)).strip()[:120]
                    for em in EMAIL_RE.findall(body):
                        if not any(bad in em.lower() for bad in ("example.", ".png", ".jpg", "sentry", "wixpress")):
                            if em not in emails:
                                emails.append(em)
                    for ph in MU_PHONE_RE.findall(body):
                        if ph not in phones and len(phones) < 5:
                            phones.append(ph)
                    low_body = body.lower()
                    if "wp-content" in low_body:
                        tech_signals.append("WordPress site (prime candidate for speed/security & automation audit)")
                    if "whatsapp" not in low_body and "wa.me" not in low_body:
                        tech_signals.append("No visible WhatsApp automation widget (strong 14-day WhatsApp Add-On angle)")
                    if "cookie" not in low_body and "privacy" not in low_body:
                        tech_signals.append("No visible Mauritius DPA 2017 / privacy notice (strong 48h Compliance Audit angle)")
        except Exception:
            pass

    # 5. Real DNS MX verification
    mx_ok, mx_note = _check_mx(clean_domain) if clean_domain else (False, "No domain found yet — enter email or website manually")

    # Suggest fallback executive email pattern if domain has valid MX but no scraped email
    suggested_email = emails[0] if emails else (f"info@{clean_domain}" if clean_domain and mx_ok else "")

    sales_angle = (
        "; ".join(tech_signals)
        if tech_signals
        else f"Position the 48-Hour Executive IT Architecture & Vendor Risk Audit (Rs 25,000–35,000 flat fee) tailored for {district} operators — zero long agency build cycles."
    )

    return {
        "ok": True,
        "company": comp,
        "contact_name": contact_name,
        "district": district,
        "brn": brn or "—",
        "primary_email": suggested_email,
        "all_emails": emails[:8],
        "phones": phones[:5],
        "domain": clean_domain,
        "website_title": website_title,
        "mx_deliverable": mx_ok,
        "mx_note": mx_note,
        "prior_contacts_found": prior_contacts,
        "tech_signals": tech_signals,
        "recommended_sales_angle": sales_angle,
    }


TOOLS = {
    "lock_on_target": lock_on_target,
    "list_warm_leads": list_warm_leads,
}
