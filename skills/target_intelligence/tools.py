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
GENERIC_PREFIXES = {"info", "contact", "admin", "hello", "sales", "support", "enquiries", "enquiry", "office", "mail", "noreply", "no-reply", "reception", "booking", "bookings", "reservations", "marketing", "hr"}
EXEC_NAME_RE = re.compile(
    r"([A-Z][a-z]{2,18}(?:[\s\-][A-Z][a-z]{2,18}){1,2})\s*[,|\-–—·\n]{1,3}\s*(?:Chief Executive|CEO|Managing Director|General Manager|Founder|Co-Founder|Director|CTO|CIO|IT Manager|Head of IT|Directeur Général)",
    re.MULTILINE,
)


def _is_generic_email(addr: str) -> bool:
    local = addr.strip().lower().split("@", 1)[0]
    return local in GENERIC_PREFIXES


def _query_hunter_domain(domain: str) -> list[dict[str, str]]:
    """Query Hunter.io Domain Search if EMAIL_OSINT_API_KEY is configured in .env."""
    import os
    api_key = (os.getenv("EMAIL_OSINT_API_KEY") or "").strip()
    if not api_key or not domain:
        return []
    try:
        with httpx.Client(timeout=6.0) as client:
            r = client.get(f"https://api.hunter.io/v2/domain-search?domain={domain}&limit=10&api_key={api_key}")
            if r.status_code != 200:
                return []
            emails = r.json().get("data", {}).get("emails") or []
            out = []
            for e in emails:
                val = str(e.get("value") or "").strip().lower()
                if not val or _is_generic_email(val):
                    continue
                name = f"{e.get('first_name') or ''} {e.get('last_name') or ''}".strip()
                out.append({"email": val, "name": name or "Executive", "role": str(e.get("position") or "Decision Maker"), "source": "verified_directory"})
            return out
    except Exception:
        return []


def _search_public_domain_emails(domain: str) -> list[str]:
    """Polite public search for non-generic @domain emails (e.g. from public press releases, PDFs, directories) when website/Hunter return none."""
    if not domain:
        return []
    found: list[str] = []
    try:
        with httpx.Client(timeout=6.0, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) aiDeven-Research/1.0"}) as client:
            r = client.get("https://html.duckduckgo.com/html/", params={"q": f'"@{domain}"'})
            if r.status_code == 200:
                for em in EMAIL_RE.findall(r.text):
                    em_l = em.lower()
                    if em_l.endswith(f"@{domain}") and not _is_generic_email(em_l) and em_l not in found:
                        found.append(em_l)
                    if len(found) >= 6:
                        break
    except Exception:
        pass
    return found


def _generate_exec_patterns(full_name: str, domain: str) -> list[str]:
    parts = [re.sub(r"[^a-z]", "", p.lower()) for p in full_name.split() if len(p) >= 2]
    if len(parts) < 2 or not domain:
        return []
    first, last = parts[0], parts[-1]
    return [f"{first}.{last}@{domain}", f"{first}@{domain}", f"{first[0]}{last}@{domain}"]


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


def _passive_osint_dns_and_ct(domain: str) -> dict[str, Any]:
    """Passive, ethical B2B OSINT: DNS TXT stack + DMARC security posture + Certificate Transparency subdomains."""
    stack: list[str] = []
    security_gaps: list[str] = []
    subdomains: list[str] = []
    try:
        import dns.resolver
        txt_records = [str(r).lower() for r in dns.resolver.resolve(domain, "TXT", lifetime=3.5)]
        joined = " ".join(txt_records)
        for label, needle in (
            ("Google Workspace", "google-site-verification"),
            ("Microsoft 365", "ms="),
            ("SPF Configured", "v=spf1"),
            ("HubSpot", "hubspot"),
            ("Zoho", "zoho"),
            ("Mailchimp", "mandrill"),
        ):
            if needle in joined:
                stack.append(label)
        if "v=spf1" not in joined:
            security_gaps.append("Missing SPF email authentication record")
        try:
            dmarc = [str(r).lower() for r in dns.resolver.resolve(f"_dmarc.{domain}", "TXT", lifetime=3.0)]
            if not any("v=dmarc1" in d for d in dmarc):
                security_gaps.append("Missing DMARC anti-spoofing policy")
        except Exception:
            security_gaps.append("Missing DMARC anti-spoofing policy (prime 48h IT Security Audit finding)")
    except Exception:
        pass

    try:
        with httpx.Client(timeout=5.0, headers={"User-Agent": "aiDeven-B2B-OSINT/1.0"}) as client:
            r = client.get(f"https://crt.sh/?q=%.{domain}&output=json")
            if r.status_code == 200:
                seen_sub: set[str] = set()
                for entry in r.json()[:80]:
                    for sub in str(entry.get("name_value", "")).splitlines():
                        sub = sub.strip().lower()
                        if sub and "*" not in sub and sub != domain and sub not in seen_sub:
                            seen_sub.add(sub)
                            subdomains.append(sub)
                        if len(subdomains) >= 10:
                            break
    except Exception:
        pass

    return {"dns_stack": stack, "security_gaps": security_gaps, "subdomains": subdomains}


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

    # 1. Search mau.db (including newly enriched emails/whatsapp/social_links columns if present)
    if MAU_DB.exists():
        with closing(sqlite3.connect(str(MAU_DB))) as conn:
            conn.row_factory = sqlite3.Row
            cols = {r[1] for r in conn.execute("PRAGMA table_info(entities);").fetchall()}
            extra = ", emails, whatsapp, social_links" if {"emails", "whatsapp", "social_links"}.issubset(cols) else ""
            row = conn.execute(
                f"SELECT legal_name, brn, vat_no, district, phones, domains{extra} FROM entities WHERE lower(legal_name) LIKE ? LIMIT 1;",
                (f"%{low[:40]}%",),
            ).fetchone()
            if row:
                brn = str(row["brn"] or "")
                district = str(row["district"] or "Mauritius")
                if row["phones"]:
                    phones.extend([p.strip() for p in str(row["phones"]).split(",") if p.strip()])
                if row["domains"]:
                    domains.extend([d.strip() for d in str(row["domains"]).split(",") if d.strip()])
                if "emails" in row.keys() and row["emails"]:
                    for em in str(row["emails"]).split(","):
                        em = em.strip().lower()
                        if em and em not in emails:
                            emails.append(em)
                if "whatsapp" in row.keys() and row["whatsapp"]:
                    wa_p = str(row["whatsapp"]).strip()
                    if wa_p and wa_p not in phones:
                        phones.insert(0, wa_p)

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

    decision_makers: list[dict[str, str]] = []
    if clean_domain:
        # 4a. Check Hunter / OSINT API for named executives first
        for dm in _query_hunter_domain(clean_domain):
            decision_makers.append(dm)
            if dm["email"] not in emails:
                emails.insert(0, dm["email"])

        # 4b. Polite multi-page scan (homepage + /about + /team + /contact) for named executives & non-generic emails
        try:
            with httpx.Client(timeout=5.5, follow_redirects=True, headers={"User-Agent": "aiDeven-Executive-Research/1.0"}) as client:
                for path in ("", "/about", "/about-us", "/team", "/leadership", "/contact"):
                    try:
                        resp = client.get(f"https://{clean_domain}{path}")
                        if resp.status_code != 200:
                            continue
                        body = resp.text[:60000]
                        if not path:
                            tm = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
                            if tm:
                                website_title = re.sub(r"\s+", " ", tm.group(1)).strip()[:120]
                            low_body = body.lower()
                            if "wp-content" in low_body:
                                tech_signals.append("WordPress site (prime candidate for speed/security & automation audit)")
                            if "whatsapp" not in low_body and "wa.me" not in low_body:
                                tech_signals.append("No visible WhatsApp automation widget (strong 14-day WhatsApp Add-On angle)")
                            if "cookie" not in low_body and "privacy" not in low_body:
                                tech_signals.append("No visible Mauritius DPA 2017 / privacy notice (strong 48h Compliance Audit angle)")
                            if not resp.headers.get("strict-transport-security"):
                                tech_signals.append("Missing HSTS security header")
                            if resp.headers.get("x-powered-by"):
                                tech_signals.append(f"Exposes server stack header ({resp.headers.get('x-powered-by')})")
                        for em in EMAIL_RE.findall(body):
                            em_l = em.lower()
                            if any(bad in em_l for bad in ("example.", ".png", ".jpg", "sentry", "wixpress")):
                                continue
                            if em_l not in emails:
                                emails.append(em_l)
                        for ph in MU_PHONE_RE.findall(body):
                            if ph not in phones and len(phones) < 5:
                                phones.append(ph)
                        # Extract named executives from stripped text
                        plain = re.sub(r"<[^>]+>", " ", body)
                        for m in EXEC_NAME_RE.finditer(plain):
                            nm = m.group(1).strip()
                            if nm and not any(d["name"].lower() == nm.lower() for d in decision_makers):
                                pats = _generate_exec_patterns(nm, clean_domain)
                                decision_makers.append({"name": nm, "role": "Executive / Director", "email": pats[0] if pats else "", "patterns": pats, "source": f"website{path or '/'}"})
                    except Exception:
                        continue
        except Exception:
            pass

    # 5. Real DNS MX + Passive B2B OSINT (TXT stack, DMARC, Certificate Transparency subdomains)
    mx_ok, mx_note = _check_mx(clean_domain) if clean_domain else (False, "No domain found yet — enter email or website manually")
    osint = _passive_osint_dns_and_ct(clean_domain) if clean_domain else {"dns_stack": [], "security_gaps": [], "subdomains": []}
    for gap in osint["security_gaps"]:
        if gap not in tech_signals:
            tech_signals.append(gap)

    # Strictly prefer named / non-generic executive emails over info@ / contact@
    direct_emails = [e for e in emails if not _is_generic_email(e)]
    # 4c. If still no direct person email on that domain, run polite public web search for "@domain"
    if not direct_emails and clean_domain:
        for pub_em in _search_public_domain_emails(clean_domain):
            if pub_em not in direct_emails:
                direct_emails.append(pub_em)
                emails.insert(0, pub_em)
    generic_emails = [e for e in emails if _is_generic_email(e)]
    dm_pattern_emails = [d["email"] for d in decision_makers if d.get("email") and not _is_generic_email(d["email"])]
    candidate_direct = direct_emails + [e for e in dm_pattern_emails if e not in direct_emails]

    if candidate_direct:
        suggested_email = candidate_direct[0]
        is_generic = False
        if decision_makers and contact_name == "Director":
            contact_name = decision_makers[0]["name"]
    elif generic_emails:
        suggested_email = generic_emails[0]
        is_generic = True
    else:
        suggested_email = ""
        is_generic = False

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
        "is_generic_inbox": is_generic,
        "direct_emails": candidate_direct[:8],
        "generic_emails": generic_emails[:5],
        "decision_makers": decision_makers[:6],
        "all_emails": (candidate_direct + generic_emails)[:10],
        "phones": phones[:5],
        "domain": clean_domain,
        "website_title": website_title,
        "mx_deliverable": mx_ok,
        "mx_note": mx_note,
        "prior_contacts_found": prior_contacts,
        "tech_signals": tech_signals,
        "dns_stack": osint["dns_stack"],
        "subdomains": osint["subdomains"],
        "recommended_sales_angle": sales_angle,
    }


def harvest_live_mauritius_companies(sector: str = "all", limit: int = 150) -> dict[str, Any]:
    """Fetch fresh, real operating Mauritian companies (hotels, travel agencies, clinics, offices) from official OpenStreetMap Overpass API and upsert into local_ai/mau.db."""
    bbox = "-20.53,57.30,-19.97,57.82"
    sec = sector.strip().lower()
    filters = []
    if sec in ("all", "travel", "hotels"):
        filters += [
            f'nwr["tourism"~"hotel|resort"]["name"]({bbox});',
            f'nwr["shop"="travel_agency"]["name"]({bbox});',
            f'nwr["office"="travel_agent"]["name"]({bbox});',
        ]
    if sec in ("all", "medical", "clinics"):
        filters += [
            f'nwr["amenity"~"clinic|hospital|dentist|doctors"]["name"]({bbox});',
        ]
    if sec in ("all", "sme", "corporate"):
        filters += [
            f'nwr["office"~"company|it|financial|accountant|estate_agent|insurance|lawyer"]["name"]({bbox});',
        ]
    if not filters:
        filters = [f'nwr["office"]["name"]({bbox});']

    query = f"[out:json][timeout:25];(\n" + "\n".join(filters) + "\n);out tags center;"
    endpoints = [
        "https://overpass.private.coffee/api/interpreter",
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
    ]
    elements: list[dict[str, Any]] = []
    used_ep = ""
    last_err = ""
    for ep in endpoints:
        try:
            with httpx.Client(timeout=28.0, headers={"User-Agent": "aiDeven-Mauritius-Directory/1.0"}) as client:
                r = client.post(ep, data={"data": query})
                if r.status_code == 200 and r.text.strip().startswith("{"):
                    elements = r.json().get("elements") or []
                    used_ep = ep
                    break
                last_err = f"HTTP {r.status_code} (non-JSON response)"
        except Exception as exc:
            last_err = str(exc)

    if not elements:
        return {"ok": False, "error": f"Could not fetch live Mauritius directory ({last_err})", "inserted": 0, "updated": 0}

    inserted = 0
    updated = 0
    with_website = 0
    with_email = 0
    samples: list[dict[str, str]] = []

    with closing(sqlite3.connect(str(MAU_DB))) as conn:
        for el in elements:
            tags = el.get("tags") or {}
            name = str(tags.get("name") or "").strip()
            if len(name) < 3:
                continue
            website = str(tags.get("website") or tags.get("contact:website") or tags.get("url") or "").strip()
            email_val = str(tags.get("email") or tags.get("contact:email") or "").strip().lower()
            phone = str(tags.get("phone") or tags.get("contact:phone") or "").strip()
            city = str(tags.get("addr:city") or tags.get("addr:suburb") or "Mauritius").strip()

            clean_dom = ""
            if website:
                clean_dom = re.sub(r"^https?://", "", website).split("/")[0].strip().lower()
                if clean_dom.startswith("www."):
                    clean_dom = clean_dom[4:]
            elif email_val and "@" in email_val:
                clean_dom = email_val.split("@", 1)[-1].lower()

            # Require at least a website, email, or phone so we only keep actionable real businesses
            if not (clean_dom or phone or email_val):
                continue

            if clean_dom:
                with_website += 1
            if email_val:
                with_email += 1

            existing = conn.execute("SELECT id FROM entities WHERE lower(legal_name) = lower(?) LIMIT 1;", (name,)).fetchone()
            if existing:
                conn.execute(
                    "UPDATE entities SET district = ?, phones = COALESCE(NULLIF(?, ''), phones), domains = COALESCE(NULLIF(?, ''), domains) WHERE id = ?;",
                    (city, phone, clean_dom, existing[0]),
                )
                updated += 1
            else:
                conn.execute(
                    "INSERT INTO entities(legal_name, brn, vat_no, is_vat_active, district, conglomerate, phones, domains) VALUES (?, '', '', 1, ?, ?, ?, ?);",
                    (name, city, sec, phone or None, clean_dom or None),
                )
                inserted += 1

            # If a direct email was published on OSM, also save it into leads_pipeline.json so Lock On Target sees it immediately
            if email_val and "@" in email_val and not _is_generic_email(email_val):
                lp = NEXUS_DATA / "leads_pipeline.json"
                rows = _load_json_safe(lp)
                if isinstance(rows, list) and not any(str(x.get("contact_email", "")).lower() == email_val for x in rows if isinstance(x, dict)):
                    rows.append({"company": name, "contact_name": "Director", "contact_email": email_val, "website": clean_dom, "sector": sec, "status": "verified_osm"})
                    lp.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")

            if len(samples) < 8:
                samples.append({"name": name, "district": city, "domain": clean_dom, "phone": phone, "email": email_val})
            if (inserted + updated) >= max(10, min(int(limit), 500)):
                break
        conn.commit()

    return {
        "ok": True,
        "source": used_ep,
        "sector": sec,
        "inserted": inserted,
        "updated": updated,
        "with_website": with_website,
        "with_email": with_email,
        "samples": samples,
    }


TOOLS = {
    "lock_on_target": lock_on_target,
    "list_warm_leads": list_warm_leads,
    "harvest_live_mauritius_companies": harvest_live_mauritius_companies,
}
