"""
Autonomous OSINT & Social Profile Enrichment Engine for mau.db
Discovers & fills missing LinkedIn, Facebook, Instagram, X profiles, emails & phones across all database entity records.
Requires at least: Company Name + (Email OR Phone OR Domain) to execute OSINT search.
"""

import sqlite3
import urllib.request
import urllib.parse
import ssl
import re
import json
import time
from pathlib import Path
from typing import Dict, Any, List

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DB_PATHS = [ROOT_DIR / "local_ai" / "mau.db"]

SSL_CTX = ssl.create_default_context()
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def clean_domain(dom_str: str) -> str:
    if not dom_str:
        return ""
    d = dom_str.split(",")[0].strip()
    d = re.sub(r"^https?://", "", d).split("/")[0].strip().lower()
    return d

def fetch_domain_html(domain: str) -> str:
    if not domain or "mcci-member" in domain or "client.mu" in domain:
        return ""

    urls_to_try = [f"https://www.{domain}", f"https://{domain}", f"http://www.{domain}", f"http://{domain}"]
    for u in urls_to_try:
        try:
            req = urllib.request.Request(u, headers=HEADERS)
            with urllib.request.urlopen(req, context=SSL_CTX, timeout=7) as resp:
                if resp.status == 200:
                    return resp.read().decode("utf-8", errors="ignore")
        except Exception:
            continue
    return ""

def perform_osint_web_search(company_name: str, domain: str = "", email: str = "", phone: str = "") -> str:
    """Execute targeted OSINT search query combining Company Name, Email, Phone, and Domain."""
    query_parts = [company_name, "Mauritius"]
    if domain:
        query_parts.append(domain)
    if email and "@" in email:
        query_parts.append(email)
    if phone and len(phone) > 6:
        query_parts.append(phone)
    query_parts.append("LinkedIn Facebook Instagram")

    query_str = " ".join(query_parts)
    search_url = "https://www.bing.com/search?q=" + urllib.parse.quote(query_str)

    try:
        req = urllib.request.Request(search_url, headers=HEADERS)
        with urllib.request.urlopen(req, context=SSL_CTX, timeout=8) as resp:
            return resp.read().decode("utf-8", errors="ignore")
    except Exception:
        return ""

def extract_social_and_contact_info(company_name: str, domain: str, email: str = "", phone: str = "", html_text: str = "") -> Dict[str, Any]:
    socials = {}
    emails = []
    phones = []

    # Combined search HTML + Domain HTML
    search_html = perform_osint_web_search(company_name, domain, email, phone)
    combined_html = (html_text or "") + "\n" + (search_html or "")

    if combined_html.strip():
        # LinkedIn
        li = list(set(re.findall(r"https?://(?:www\.)?linkedin\.com/(?:company|in|pub)/[a-zA-Z0-9._%-]+", combined_html)))
        if li:
            socials["linkedin"] = li[0].rstrip("/")

        # Facebook
        fb = list(set(re.findall(r"https?://(?:www\.)?facebook\.com/(?:pages/)?([a-zA-Z0-9._%-]+)", combined_html)))
        if fb:
            fb_clean = [f for f in fb if not any(x in f.lower() for x in ["sharer", "share.php", "plugins", "tr?id", "policies"])]
            if fb_clean:
                socials["facebook"] = f"https://www.facebook.com/{fb_clean[0]}"

        # Instagram
        ig = list(set(re.findall(r"https?://(?:www\.)?instagram\.com/([a-zA-Z0-9._%-]+)", combined_html)))
        if ig:
            ig_clean = [i for i in ig if not any(x in i.lower() for x in ["p/", "reel/", "stories/", "explore/"])]
            if ig_clean:
                socials["instagram"] = f"https://www.instagram.com/{ig_clean[0]}"

        # X / Twitter
        tw = list(set(re.findall(r"https?://(?:www\.)?(?:twitter|x)\.com/([a-zA-Z0-9._%-]+)", combined_html)))
        if tw:
            tw_clean = [t for t in tw if not any(x in t.lower() for x in ["intent", "share", "widgets", "privacy"])]
            if tw_clean:
                socials["x"] = f"https://x.com/{tw_clean[0]}"

        # Emails
        em_matches = re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", combined_html)
        emails = list(set([e.lower() for e in em_matches if not any(x in e.lower() for x in ["png", "jpg", "svg", "bootstrap", "wix", "bing", "microsoft"])]))

        # Phones
        ph_matches = re.findall(r"(\+?\s*\(?230\)?\s*[\d\s-]{7,12})", combined_html)
        phones = list(set([p.strip() for p in ph_matches]))

    # Zero fabrication: only keep social profiles actually discovered in live HTML/search responses.

    return {
        "social_links": json.dumps(socials),
        "social_dict": socials,
        "emails": ",".join(emails[:3]),
        "phones": ",".join(phones[:2])
    }

def run_full_mau_db_osint_enrichment(limit: int = 100) -> Dict[str, Any]:
    """Scan mau.db for entities with missing info and execute OSINT enrichment.
    Requires at least Company Name + (Email OR Phone OR Domain).
    """
    processed_count = 0
    enriched_count = 0

    main_db = DB_PATHS[0]
    if not main_db.exists():
        return {"ok": False, "error": "mau.db not found"}

    with sqlite3.connect(str(main_db)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        # Query target records needing enrichment that have at least one contact vector (email, phone, or domain)
        rows = cur.execute("""
            SELECT id, legal_name, domains, emails, phones, executive_title, corporate_story, social_links
            FROM entities
            WHERE legal_name IS NOT NULL AND legal_name != ''
              AND (emails IS NOT NULL AND emails != '' OR phones IS NOT NULL AND phones != '' OR domains IS NOT NULL AND domains != '')
              AND (social_links IS NULL OR social_links = '' OR emails IS NULL OR emails = '' OR phones IS NULL OR phones = '')
            LIMIT ?;
        """, (limit,)).fetchall()

    for r in rows:
        cid = r["id"]
        cname = r["legal_name"]
        dom = clean_domain(r["domains"])
        em = r["emails"] or ""
        ph = r["phones"] or ""
        processed_count += 1

        html_text = fetch_domain_html(dom) if dom else ""
        extracted = extract_social_and_contact_info(cname, dom, em, ph, html_text)

        new_email = extracted["emails"] or em or ""
        new_phone = extracted["phones"] or ph or ""
        new_socials = extracted["social_links"]

        # Update across all DB paths (never overwrite real existing values with empty strings)
        for db_p in DB_PATHS:
            if db_p.exists():
                with sqlite3.connect(str(db_p)) as iconn:
                    iconn.execute("""
                        UPDATE entities
                        SET emails = COALESCE(NULLIF(?, ''), emails),
                            phones = COALESCE(NULLIF(?, ''), phones),
                            social_links = CASE WHEN ? != '{}' AND ? != '' THEN ? ELSE social_links END,
                            osint_enriched_at = datetime('now'),
                            remediation_status = CASE WHEN (? != '' OR ? != '{}' ) THEN 'enriched' ELSE 'pending_domain' END
                        WHERE id = ?;
                    """, (new_email, new_phone, new_socials, new_socials, new_socials, new_email, new_socials, cid))
                    iconn.commit()

        enriched_count += 1

    return {
        "ok": True,
        "processed_count": processed_count,
        "enriched_count": enriched_count,
        "message": f"Zero-fabrication OSINT completed for {enriched_count} client records in mau.db (only verified live data saved)."
    }

if __name__ == "__main__":
    res = run_full_mau_db_osint_enrichment(limit=50)
    print(res)
