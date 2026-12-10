#!/usr/bin/env python3
"""
aiDeven Resumable Mauritius Directory Enricher
----------------------------------------------
Polite, resumable public-data enricher for `local_ai/mau.db` (`entities` table):
  1. Adds additive columns (`emails`, `whatsapp`, `social_links`, `mx_valid`, `enriched_at`) safely.
  2. Prioritizes real named Mauritian companies with domains first, then phones, then remaining named companies.
  3. For each company:
     - Discovers official domain (if missing) via polite public DuckDuckGo search (`"<company>" Mauritius`).
     - Fetches public homepage + `/contact` + `/about` + `/team` to extract:
       * Verified non-generic emails (and fallback emails)
       * Mauritius mobile WhatsApp numbers (`+230 5xxx xxxx`) & `wa.me` links
       * Public social links (Facebook, LinkedIn, Instagram)
     - Verifies DNS MX deliverability (`dnspython`).
  4. Saves progress to `local_ai/mau.db` and `data/enrichment_progress.json` every company so it is 100% resumable.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parent.parent.parent
MAU_DB = ROOT / "local_ai" / "mau.db"
PROGRESS_FILE = ROOT / "data" / "enrichment_progress.json"
LOG_FILE = ROOT / "data" / "directory_enrichment.log"

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
MU_PHONE_RE = re.compile(r"(?:\+?230[\s\-]?)?[245678]\d{2}[\s\-]?\d{4}")
SOCIAL_RE = re.compile(r"https?://(?:www\.)?(?:facebook\.com|linkedin\.com/company|instagram\.com)/[A-Za-z0-9._\-/%]+", re.I)
WA_LINK_RE = re.compile(r"https?://(?:wa\.me|api\.whatsapp\.com/send\?phone=)(\d{8,15})", re.I)

GENERIC_PREFIXES = {"info", "contact", "admin", "hello", "sales", "support", "enquiries", "enquiry", "office", "mail", "noreply", "no-reply", "reception"}
SKIP_DOMAINS = {"facebook.com", "linkedin.com", "instagram.com", "twitter.com", "x.com", "youtube.com", "wikipedia.org", "yellowpages", "mauritius.org", "duckduckgo.com", "google.com"}


def log_line(msg: str) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line, flush=True)


def ensure_columns() -> None:
    with closing(sqlite3.connect(str(MAU_DB), timeout=20.0)) as conn:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(entities);").fetchall()}
        for col, ddl in (
            ("emails", "TEXT DEFAULT ''"),
            ("whatsapp", "TEXT DEFAULT ''"),
            ("social_links", "TEXT DEFAULT ''"),
            ("mx_valid", "INTEGER DEFAULT 0"),
            ("enriched_at", "TEXT DEFAULT ''"),
        ):
            if col not in cols:
                conn.execute(f"ALTER TABLE entities ADD COLUMN {col} {ddl};")
        conn.commit()


def extract_mu_mobile(phones: list[str]) -> str:
    for raw in phones:
        d = re.sub(r"\D", "", str(raw))
        if len(d) == 8 and d.startswith("5"):
            return "+230" + d
        if len(d) == 11 and d.startswith("2305"):
            return "+" + d
    return ""


def check_mx(domain: str) -> bool:
    if not domain:
        return False
    try:
        import dns.resolver
        ans = dns.resolver.resolve(domain, "MX", lifetime=3.5)
        return len(ans) > 0
    except Exception:
        return False


def discover_domain_and_socials(client: httpx.Client, company: str) -> tuple[str, list[str]]:
    """Polite public search for a Mauritian company's official website and public social pages."""
    dom = ""
    socials: list[str] = []
    try:
        r = client.get("https://html.duckduckgo.com/html/", params={"q": f'"{company}" Mauritius'})
        if r.status_code != 200:
            return "", []
        text = r.text
        for s in SOCIAL_RE.findall(text):
            s_clean = s.rstrip(".,;\"'")
            if s_clean not in socials and len(socials) < 4:
                socials.append(s_clean)
        for m in re.finditer(r"uddg=https?%3A%2F%2F([^%&\"']+)", text):
            cand = m.group(1).lower().split("%2f")[0]
            if cand.startswith("www."):
                cand = cand[4:]
            if "." in cand and not any(bad in cand for bad in SKIP_DOMAINS):
                dom = cand
                break
    except Exception:
        pass
    return dom, socials


def enrich_one(client: httpx.Client, row: dict[str, Any]) -> dict[str, Any]:
    name = str(row["legal_name"] or "").strip()
    existing_dom = str(row["domains"] or "").split(",")[0].strip().lower()
    dom = re.sub(r"^https?://", "", existing_dom).split("/")[0].replace("www.", "") if existing_dom else ""
    phones = [p.strip() for p in str(row["phones"] or "").split(",") if p.strip()]
    emails: list[str] = []
    socials: list[str] = []
    wa_mobile = extract_mu_mobile(phones)

    if not dom:
        dom, found_socials = discover_domain_and_socials(client, name)
        socials.extend(found_socials)

    if dom:
        for path in ("", "/contact", "/contact-us", "/about", "/about-us"):
            try:
                resp = client.get(f"https://{dom}{path}", timeout=5.5)
                if resp.status_code != 200:
                    continue
                body = resp.text[:70000]
                for em in EMAIL_RE.findall(body):
                    em_l = em.lower()
                    if any(b in em_l for b in ("example.", ".png", ".jpg", ".svg", "sentry", "wixpress")):
                        continue
                    if em_l not in emails:
                        emails.append(em_l)
                for ph in MU_PHONE_RE.findall(body):
                    if ph not in phones and len(phones) < 8:
                        phones.append(ph)
                for wm in WA_LINK_RE.findall(body):
                    if not wa_mobile:
                        wa_mobile = "+" + wm
                for sc in SOCIAL_RE.findall(body):
                    sc_c = sc.rstrip(".,;\"'")
                    if sc_c not in socials and len(socials) < 5:
                        socials.append(sc_c)
            except Exception:
                continue

    if not wa_mobile:
        wa_mobile = extract_mu_mobile(phones)

    # Sort direct/named emails ahead of generic info@/contact@
    direct = [e for e in emails if e.split("@", 1)[0] not in GENERIC_PREFIXES]
    generic = [e for e in emails if e.split("@", 1)[0] in GENERIC_PREFIXES]
    ordered_emails = (direct + generic)[:6]
    mx_ok = 1 if (dom and check_mx(dom)) else 0

    return {
        "id": row["id"],
        "domain": dom,
        "phones": ", ".join(phones[:6]),
        "emails": ", ".join(ordered_emails),
        "whatsapp": wa_mobile,
        "social_links": ", ".join(socials[:4]),
        "mx_valid": mx_ok,
    }


def run_enrichment(max_companies: int = 1000, delay_sec: float = 0.6) -> dict[str, Any]:
    ensure_columns()
    with closing(sqlite3.connect(str(MAU_DB), timeout=20.0)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT id, legal_name, domains, phones
            FROM entities
            WHERE (enriched_at IS NULL OR enriched_at = '')
              AND legal_name GLOB '*[A-Za-z]*'
              AND length(legal_name) > 4
            ORDER BY
              CASE WHEN domains IS NOT NULL AND length(domains) > 3 THEN 0
                   WHEN phones IS NOT NULL AND length(phones) > 3 THEN 1
                   ELSE 2 END,
              id ASC
            LIMIT ?;
            """,
            (max_companies,),
        ).fetchall()
        targets = [dict(r) for r in rows]

    log_line(f"Starting resumable Mauritius Directory enrichment for {len(targets)} unenriched companies...")
    stats = {
        "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "target_batch": len(targets),
        "processed": 0,
        "found_email": 0,
        "found_whatsapp": 0,
        "found_social": 0,
        "mx_verified": 0,
        "running": True,
    }

    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) aiDeven-DirectoryEnricher/1.0"}
    with httpx.Client(timeout=7.0, follow_redirects=True, headers=headers) as client:
        for row in targets:
            res = enrich_one(client, row)
            now_iso = time.strftime("%Y-%m-%d %H:%M:%S")
            with closing(sqlite3.connect(str(MAU_DB), timeout=20.0)) as conn:
                conn.execute(
                    """
                    UPDATE entities
                    SET domains = COALESCE(NULLIF(?, ''), domains),
                        phones = COALESCE(NULLIF(?, ''), phones),
                        emails = ?,
                        whatsapp = ?,
                        social_links = ?,
                        mx_valid = ?,
                        enriched_at = ?
                    WHERE id = ?;
                    """,
                    (res["domain"], res["phones"], res["emails"], res["whatsapp"], res["social_links"], res["mx_valid"], now_iso, res["id"]),
                )
                conn.commit()

            stats["processed"] += 1
            if res["emails"]:
                stats["found_email"] += 1
            if res["whatsapp"]:
                stats["found_whatsapp"] += 1
            if res["social_links"]:
                stats["found_social"] += 1
            if res["mx_valid"]:
                stats["mx_verified"] += 1

            if stats["processed"] % 5 == 0 or res["emails"] or res["whatsapp"]:
                log_line(
                    f"[{stats['processed']}/{len(targets)}] {row['legal_name'][:42]} -> "
                    f"dom={res['domain'] or '-'} | email={res['emails'].split(',')[0] if res['emails'] else '-'} | "
                    f"wa={res['whatsapp'] or '-'} | mx={res['mx_valid']}"
                )
            if stats["processed"] % 5 == 0:
                PROGRESS_FILE.parent.mkdir(parents=True, exist_ok=True)
                PROGRESS_FILE.write_text(json.dumps(stats, indent=2), encoding="utf-8")
            time.sleep(delay_sec)

    stats["running"] = False
    stats["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    PROGRESS_FILE.parent.mkdir(parents=True, exist_ok=True)
    PROGRESS_FILE.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    log_line(f"Batch complete: {stats}")
    return stats


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=1500, help="Companies to enrich in this resumable pass")
    ap.add_argument("--delay", type=float, default=0.5, help="Polite delay between companies (seconds)")
    ns = ap.parse_args()
    run_enrichment(max_companies=ns.limit, delay_sec=ns.delay)
