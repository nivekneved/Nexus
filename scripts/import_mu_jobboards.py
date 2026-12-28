"""Import Mauritius hiring companies from myjob.mu and careers.mu sitemaps into entities."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import html as html_lib
import os
from pathlib import Path
import re
import shutil
import sqlite3
import sys
from urllib.parse import urlparse

import httpx

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nexus.data.db import get_mau_db_path

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
IGNORE_DOMAINS = (
    "myjob.mu", "careers.mu", "vitae.mu", "google.com", "gstatic.com", "googleapis.com",
    "cloudfront.net", "cdnjs.cloudflare.com", "fonts.googleapis.com", "w3.org",
    "facebook.com", "instagram.com", "linkedin.com", "twitter.com", "x.com",
    "youtube.com", "tiktok.com", "wa.me", "whatsapp.com", "apple.com", "play.google.com",
    "onetrust.com", "cookielaw.org", "hotjar.com", "googletagmanager.com",
)
IGNORE_EMAILS = ("jobs@careers.mu", "info@myjob.mu", "support@myjob.mu", "sales@myjob.mu")
IGNORE_PHONES = ("442033754140", "2033754140")
SOCIAL_IGNORE = ("myjobrecruitment", "myjob-mu", "careersmauritius")
SOCIAL_DOMAINS = ("facebook.com", "instagram.com", "linkedin.com", "twitter.com", "x.com", "youtube.com")


def _resolve_db_path() -> Path:
    env_file = ROOT / ".env"
    if not os.environ.get("MAU_DB_PATH") and env_file.exists():
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if s.startswith("MAU_DB_PATH="):
                val = s.split("=", 1)[1].strip().strip('"').strip("'")
                if val:
                    os.environ["MAU_DB_PATH"] = val
                break
    return Path(get_mau_db_path())


def _clean_text(raw: str) -> str:
    txt = re.sub(r"<[^>]+>", " ", raw or "")
    return re.sub(r"\s+", " ", html_lib.unescape(txt)).strip()


def _norm_name(name: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", (name or "").lower())).strip()


def _norm_phone(raw: str) -> str:
    digits = re.sub(r"\D+", "", raw or "")
    if any(digits.endswith(bad) for bad in IGNORE_PHONES):
        return ""
    if digits.startswith("230") and len(digits) in (10, 11):
        digits = digits[3:]
    if len(digits) in (7, 8):
        return f"+230 {digits}"
    return ""


def _phone_key(phone: str) -> str:
    d = re.sub(r"\D+", "", phone or "")
    if d.startswith("230") and len(d) in (10, 11):
        return d[3:]
    return d[-8:] if len(d) >= 8 else d


def _root_domain(url_or_host: str) -> str:
    host = (urlparse(url_or_host).hostname or url_or_host or "").lower().removeprefix("www.")
    for prefix in ("careers.", "career.", "jobs.", "job.", "apply.", "talent.", "recrutement."):
        if host.startswith(prefix) and host.count(".") >= 2:
            host = host[len(prefix):]
    return host


def _extract_contacts(html: str) -> tuple[str, str, str, str]:
    phones: list[str] = []
    for raw_tel in re.findall(r'href="tel:([^"]+)"', html):
        p = _norm_phone(raw_tel)
        if p and p not in phones:
            phones.append(p)

    emails: list[str] = []
    for raw_mail in re.findall(r'href="mailto:([^"?]+)', html, re.I):
        em = raw_mail.strip().lower()
        if "@" in em and em not in IGNORE_EMAILS and not em.endswith(("@myjob.mu", "@careers.mu")):
            if em not in emails:
                emails.append(em)

    domains: list[str] = []
    socials: list[str] = []
    for href in re.findall(r'href="(https?://[^"]+)"', html):
        low = href.lower()
        if any(si in low for si in SOCIAL_IGNORE):
            continue
        if any(sd in low for sd in SOCIAL_DOMAINS):
            if href not in socials and len(socials) < 5:
                socials.append(href)
            continue
        if any(ig in low for ig in IGNORE_DOMAINS):
            continue
        host = _root_domain(href)
        if host and "." in host and len(host) <= 80 and host not in domains:
            domains.append(host)

    return "; ".join(phones[:3]), "; ".join(emails[:3]), "; ".join(domains[:2]), "; ".join(socials[:4])


def _fetch_myjob_profile(client: httpx.Client, url: str) -> dict | None:
    try:
        r = client.get(url, timeout=18, follow_redirects=True)
        if r.status_code != 200:
            return None
        html = r.text
        m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
        name = _clean_text(m_h1.group(1)) if m_h1 else ""
        if not name or len(name) < 2 or name.lower() in ("companies", "myjob", "jobs in mauritius"):
            return None
        phones, emails, domains, socials = _extract_contacts(html)
        return {
            "legal_name": name[:200],
            "phones": phones,
            "emails": emails,
            "domains": domains,
            "social_links": socials,
            "source": "myjob_mu",
        }
    except Exception:
        return None


def _fetch_careers_profile(client: httpx.Client, url: str) -> dict | None:
    try:
        r = client.get(url, timeout=18, follow_redirects=True)
        if r.status_code != 200:
            return None
        html = r.text
        m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
        name = _clean_text(m_h1.group(1)) if m_h1 else ""
        if not name or len(name) < 2 or "employer" in name.lower() and len(name) < 12:
            return None
        phones, emails, domains, socials = _extract_contacts(html)
        return {
            "legal_name": name[:200],
            "phones": phones,
            "emails": emails,
            "domains": domains,
            "social_links": socials,
            "source": "careers_mu",
        }
    except Exception:
        return None


def _collect_myjob_urls(client: httpx.Client) -> list[str]:
    sm = client.get("https://www.myjob.mu/sitemap.xml", timeout=20).text
    locs = re.findall(r"<loc>(.*?)</loc>", sm)
    return sorted({
        l.strip() for l in locs
        if "/companies/" in l.lower() and l.rstrip("/").split("/")[-2].isdigit()
    })


def _collect_careers_urls(client: httpx.Client) -> list[str]:
    sm = client.get("https://careers.mu/sitemap_index.xml", timeout=20).text
    raw_locs = re.findall(r"<loc>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</loc>", sm)
    return sorted({
        l.strip() for l in raw_locs
        if "/employer/" in l.lower() and l.strip().rstrip("/") != "https://careers.mu/employer"
    })


def _backup_db(db_path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    bdir = ROOT / "backups"
    bdir.mkdir(parents=True, exist_ok=True)
    dest = bdir / f"mau_pre_jobboards_{ts}.db"
    shutil.copy2(db_path, dest)
    return dest


def _merge_into_db(db_path: Path, records: list[dict], dry_run: bool = False) -> None:
    if not dry_run:
        print(f"Backup: {_backup_db(db_path)}")

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    before_total = conn.execute("SELECT COUNT(*) FROM entities").fetchone()[0]

    by_name: dict[str, int] = {}
    by_domain: dict[str, int] = {}
    by_phone: dict[str, int] = {}
    existing: dict[int, dict] = {}
    for row in conn.execute("SELECT id, legal_name, phones, domains, emails, social_links FROM entities"):
        d = dict(row)
        eid = d["id"]
        existing[eid] = d
        nk = _norm_name(d["legal_name"] or "")
        if nk and nk not in by_name:
            by_name[nk] = eid
        for dom in re.split(r"[;,|\s]+", d["domains"] or ""):
            rd = _root_domain(dom)
            if rd and "." in rd and rd not in by_domain:
                by_domain[rd] = eid
        for part in re.split(r"[;,|/]+", d["phones"] or ""):
            pk = _phone_key(part)
            if len(pk) >= 7 and pk not in by_phone:
                by_phone[pk] = eid

    inserted = 0
    merged = 0
    fields_filled = 0
    skipped = 0
    now_iso = datetime.now(timezone.utc).isoformat()

    for rec in records:
        nk = _norm_name(rec["legal_name"])
        first_dom = _root_domain(rec["domains"].split(";")[0].strip()) if rec["domains"] else ""
        first_pk = _phone_key(rec["phones"].split(";")[0]) if rec["phones"] else ""
        eid = by_name.get(nk) or (by_domain.get(first_dom) if first_dom else None) or (by_phone.get(first_pk) if len(first_pk) >= 7 else None)

        if eid is not None:
            ex = existing[eid]
            updates: dict[str, str] = {}
            for col in ("phones", "emails", "domains", "social_links"):
                if not (ex.get(col) or "").strip() and (rec.get(col) or "").strip():
                    updates[col] = rec[col].strip()
                    ex[col] = rec[col].strip()
            if updates:
                merged += 1
                fields_filled += len(updates)
                if not dry_run:
                    sets = ", ".join(f"{k}=?" for k in updates) + ", enriched_at=?"
                    vals = list(updates.values()) + [now_iso, eid]
                    conn.execute(f"UPDATE entities SET {sets} WHERE id=?", vals)
            else:
                skipped += 1
        else:
            inserted += 1
            if not dry_run:
                cur = conn.execute(
                    """
                    INSERT INTO entities (
                        legal_name, phones, domains, emails, social_links,
                        is_vat_active, mx_valid, breach_exposed_flag, manual_lock,
                        enriched_at, enrichment_source, lifecycle_status
                    ) VALUES (?, ?, ?, ?, ?, 0, 0, 0, 0, ?, ?, 'active')
                    """,
                    (
                        rec["legal_name"], rec["phones"], rec["domains"],
                        rec["emails"], rec["social_links"], now_iso, rec["source"],
                    ),
                )
                new_id = cur.lastrowid
                existing[new_id] = dict(rec)
                if nk:
                    by_name[nk] = new_id
                if first_dom:
                    by_domain[first_dom] = new_id
                if len(first_pk) >= 7:
                    by_phone[first_pk] = new_id

    if not dry_run:
        conn.commit()
    after_total = conn.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
    integ = conn.execute("PRAGMA integrity_check").fetchone()[0]
    conn.close()
    print(f"entities: {before_total} -> {after_total} (inserted={inserted}, merged={merged}, fields_filled={fields_filled}, skipped={skipped})")
    print(f"integrity_check: {integ}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    limits = httpx.Limits(max_connections=args.workers, max_keepalive_connections=args.workers)
    records: list[dict] = []
    with httpx.Client(headers=HEADERS, limits=limits, timeout=20, follow_redirects=True) as client:
        myjob_urls = _collect_myjob_urls(client)
        careers_urls = _collect_careers_urls(client)
        print(f"[jobboards] myjob.mu={len(myjob_urls)} | careers.mu={len(careers_urls)}")

        done = 0
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = [ex.submit(_fetch_myjob_profile, client, u) for u in myjob_urls]
            futs += [ex.submit(_fetch_careers_profile, client, u) for u in careers_urls]
            total = len(futs)
            for fut in as_completed(futs):
                done += 1
                item = fut.result()
                if item:
                    records.append(item)
                if done % 150 == 0 or done == total:
                    print(f"  [jobboards] {done}/{total} | parsed={len(records)}")

    by_src: dict[str, int] = {}
    with_dom = sum(1 for r in records if r["domains"])
    with_tel = sum(1 for r in records if r["phones"])
    with_em = sum(1 for r in records if r["emails"])
    for r in records:
        by_src[r["source"]] = by_src.get(r["source"], 0) + 1
    print(f"[jobboards] total={len(records)} by_src={by_src} | domains={with_dom} phones={with_tel} emails={with_em}")

    db_path = _resolve_db_path()
    print(f"[jobboards] target db: {db_path}")
    _merge_into_db(db_path, records, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
