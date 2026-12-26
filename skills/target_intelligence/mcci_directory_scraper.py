"""
MCCI (Mauritius Chamber of Commerce and Industry) Web Scraper & mau.db Ingestion Engine.
Scrapes the MCCI Members Directory (https://mcci.org/en/membership/members-directory/)
and adds all corporate contacts into our Golden Goose (mau.db).
"""
from contextlib import closing
import sqlite3
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
MAU_DB = ROOT / "local_ai" / "mau.db"

def scrape_mcci_directory():
    import httpx
    from bs4 import BeautifulSoup
    url = "https://mcci.org/en/membership/members-directory/?alph=A..Z"
    print(f"📡 Fetching MCCI Directory: {url}")

    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    try:
        with httpx.Client(timeout=15.0) as client:
            r = client.get(url, headers=headers)

        if r.status_code != 200:
            print(f"❌ Failed to fetch MCCI directory (HTTP {r.status_code})")
            return {"ok": False, "error": f"HTTP {r.status_code}"}

        soup = BeautifulSoup(r.text, "html.parser")
        # Find all company blocks (This selector is generic, will adapt based on MCCI structure)
        companies = []

        # MCCI directory typically uses class 'member-item' or inside table rows
        for item in soup.select('.member-item, .directory-list li, tr.member'):
            name_el = item.select_one('h3, .title, .company-name')
            email_el = item.select_one('a[href^="mailto:"]')
            website_el = item.select_one('a.website, a[target="_blank"]')
            phone_el = item.select_one('.phone, .tel')

            if name_el:
                c_name = name_el.get_text(strip=True)
                c_email = email_el.get('href').replace('mailto:', '').strip() if email_el else ""
                c_web = website_el.get('href').replace('http://', '').replace('https://', '').strip().strip('/') if website_el else ""
                c_phone = phone_el.get_text(strip=True) if phone_el else ""

                if c_name and (c_email or c_web):
                    companies.append({
                        "name": c_name,
                        "email": c_email,
                        "domain": c_web,
                        "phone": c_phone
                    })

        print(f"🔍 Discovered {len(companies)} companies on MCCI directory page.")

        # Ingest into mau.db
        new_added = 0
        if MAU_DB.exists() and companies:
            with closing(sqlite3.connect(str(MAU_DB))) as conn:
                for c in companies:
                    row = conn.execute("SELECT id FROM entities WHERE lower(legal_name) = lower(?) OR (domains != '' AND lower(domains) = lower(?));", (c["name"], c["domain"])).fetchone()
                    if not row:
                        conn.execute(
                            "INSERT INTO entities (legal_name, domains, emails, phones, district, lifecycle_status, executive_title, corporate_story, enriched_at) VALUES (?, ?, ?, ?, 'Mauritius', 'prospect', 'MCCI Registered Business', 'Registered member of the Mauritius Chamber of Commerce and Industry (MCCI).', datetime('now'));",
                            (c["name"], c["domain"], c["email"], c["phone"])
                        )
                        new_added += 1
                conn.commit()

        return {"ok": True, "scraped": len(companies), "new_added": new_added}

    except Exception as e:
        print(f"❌ Scraper error: {e}")
        return {"ok": False, "error": str(e)}

if __name__ == "__main__":
    res = scrape_mcci_directory()
    print("MCCI Scraper Result:", res)
