"""Crawl expat.com/fr/entreprises/afrique/ile-maurice/ and merge MU businesses into entities."""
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

BASE_URL = "https://www.expat.com/fr/entreprises/afrique/ile-maurice/"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
IGNORE_DOMAINS = (
    "expat.com", "google.com", "gstatic.com", "googleapis.com",
    "facebook.com", "instagram.com", "linkedin.com", "twitter.com",
    "x.com", "youtube.com", "tiktok.com", "wa.me", "whatsapp.com",
)
SOCIAL_DOMAINS = ("facebook.com", "instagram.com", "linkedin.com", "twitter.com", "x.com", "youtube.com")


def _clean_text(raw: str) -> str:
    txt = re.sub(r"<[^>]+>", " ", raw or "")
    txt = html_lib.unescape(txt)
    return re.sub(r"\s+", " ", txt).strip()


def _norm_name(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", " ", (name or "").lower()).strip()
    return re.sub(r"\s+", " ", s)


def _norm_mu_phone(raw: str) -> str:
    digits = re.sub(r"\D+", "", raw or "")
    if digits.startswith("230") and len(digits) in (10, 11):
        digits = digits[3:]
    if len(digits) in (7, 8):
        return f"+230 {digits}"
    if raw and digits.startswith("00"):
        return "+" + digits[2:]
    return f"+{digits}" if len(digits) >= 8 else ""


def _phone_key(phone: str) -> str:
    d = re.sub(r"\D+", "", phone or "")
    if d.startswith("230") and len(d) in (10, 11):
        return d[3:]
    return d[-8:] if len(d) >= 8 else d


def _extract_category_urls(home_html: str) -> list[str]:
    paths = set(re.findall(r"/fr/entreprises/afrique/ile-maurice/\d+_[a-z0-9_-]+(?:/\d+_[a-z0-9_-]+)?/", home_html))
    return sorted("https://www.expat.com" + p for p in paths)


def _parse_articles(page_html: str, default_cat: str) -> list[dict]:
    items: list[dict] = []
    for art in re.findall(r'<article class="business-directory-row.*?</article>', page_html, re.S):
        m_name = re.search(r'business-directory-row__name"[^>]*>(.*?)</(?:span|a)>', art, re.S)
        name = _clean_text(m_name.group(1)) if m_name else ""
        if not name or len(name) < 2:
            continue

        m_cat = re.search(r'business-directory-row__category"[^>]*>(.*?)</(?:span|a)>', art, re.S)
        cat = _clean_text(m_cat.group(1)) if m_cat else default_cat

        m_addr = re.search(r'business-directory-row__address"[^>]*>(.*?)</span>', art, re.S)
        addr = _clean_text(m_addr.group(1)) if m_addr else ""

        phones: list[str] = []
        for raw_tel in re.findall(r'href="tel:([^"]+)"', art):
            p = _norm_mu_phone(raw_tel)
            if p and p not in phones:
                phones.append(p)

        emails: list[str] = []
        for raw_mail in re.findall(r'href="mailto:([^"?]+)', art, re.I):
            em = raw_mail.strip().lower()
            if "@" in em and "expat.com" not in em and em not in emails:
                emails.append(em)

        domains: list[str] = []
        socials: list[str] = []
        for href in re.findall(r'href="(https?://[^"]+)"', art):
            low = href.lower()
            if any(sd in low for sd in SOCIAL_DOMAINS):
                if href not in socials:
                    socials.append(href)
                continue
            if any(ig in low for ig in IGNORE_DOMAINS):
                continue
            host = (urlparse(href).hostname or "").lower().removeprefix("www.")
            if host and "." in host and host not in domains:
                domains.append(host)

        items.append({
            "legal_name": name[:200],
            "district": addr[:120],
            "category": cat[:80],
            "phones": "; ".join(phones),
            "emails": "; ".join(emails),
            "domains": "; ".join(domains),
            "social_links": "; ".join(socials),
        })
    return items


def _fetch_category(client: httpx.Client, url: str) -> list[dict]:
    cat_slug = url.rstrip("/").split("/")[-1]
    try:
        r = client.get(url, timeout=20, follow_redirects=True)
        if r.status_code != 200:
            return []
        return _parse_articles(r.text, cat_slug)
    except Exception:
        return []


def _backup_db(db_path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    bdir = ROOT / "backups"
    bdir.mkdir(parents=True, exist_ok=True)
    dest = bdir / f"mau_pre_expat_mu_{ts}.db"
    shutil.copy2(db_path, dest)
    return dest


def _merge_into_db(db_path: Path, records: list[dict], dry_run: bool = False) -> None:
    if not dry_run:
        bpath = _backup_db(db_path)
        print(f"Backup: {bpath}")

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    before_total = conn.execute("SELECT COUNT(*) FROM entities").fetchone()[0]

    by_name: dict[str, int] = {}
    by_phone: dict[str, int] = {}
    existing_rows: dict[int, dict] = {}
    for row in conn.execute("SELECT id, legal_name, district, phones, domains, emails, social_links FROM entities"):
        d = dict(row)
        eid = d["id"]
        existing_rows[eid] = d
        nk = _norm_name(d["legal_name"] or "")
        if nk and nk not in by_name:
            by_name[nk] = eid
        for part in re.split(r"[;,|/]+", d["phones"] or ""):
            pk = _phone_key(part)
            if len(pk) >= 7 and pk not in by_phone:
                by_phone[pk] = eid

    inserted = 0
    merged = 0
    enriched_fields = 0
    skipped = 0
    now_iso = datetime.now(timezone.utc).isoformat()

    for rec in records:
        nk = _norm_name(rec["legal_name"])
        pk = _phone_key(rec["phones"].split(";")[0]) if rec["phones"] else ""
        eid = by_name.get(nk) or (by_phone.get(pk) if len(pk) >= 7 else None)

        if eid is not None:
            ex = existing_rows[eid]
            updates: dict[str, str] = {}
            for col in ("phones", "emails", "domains", "social_links", "district"):
                cur_val = (ex.get(col) or "").strip()
                new_val = (rec.get(col) or "").strip()
                if not cur_val and new_val:
                    updates[col] = new_val
                    ex[col] = new_val
            if updates:
                merged += 1
                enriched_fields += len(updates)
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
                        legal_name, district, phones, domains, emails, social_links,
                        is_vat_active, mx_valid, breach_exposed_flag, manual_lock,
                        enriched_at, enrichment_source, lifecycle_status
                    ) VALUES (?, ?, ?, ?, ?, ?, 0, 0, 0, 0, ?, 'expat_mu', 'active')
                    """,
                    (
                        rec["legal_name"], rec["district"], rec["phones"],
                        rec["domains"], rec["emails"], rec["social_links"], now_iso,
                    ),
                )
                new_id = cur.lastrowid
                existing_rows[new_id] = dict(rec)
                if nk:
                    by_name[nk] = new_id
                if len(pk) >= 7:
                    by_phone[pk] = new_id

    if not dry_run:
        conn.commit()
    after_total = conn.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
    integ = conn.execute("PRAGMA integrity_check").fetchone()[0]
    conn.close()
    print(f"entities: {before_total} -> {after_total} (inserted={inserted}, merged={merged}, fields_filled={enriched_fields}, skipped={skipped})")
    print(f"integrity_check: {integ}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    limits = httpx.Limits(max_connections=args.workers, max_keepalive_connections=args.workers)
    with httpx.Client(headers=HEADERS, limits=limits, timeout=20) as client:
        home = client.get(BASE_URL, follow_redirects=True)
        home.raise_for_status()
        cat_urls = _extract_category_urls(home.text)
        print(f"[expat_mu] categories queued: {len(cat_urls)}")

        deduped: dict[tuple[str, str], dict] = {}
        done = 0
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = [ex.submit(_fetch_category, client, u) for u in cat_urls]
            for fut in as_completed(futs):
                done += 1
                for item in fut.result():
                    key = (_norm_name(item["legal_name"]), _phone_key(item["phones"].split(";")[0]) if item["phones"] else "")
                    if key not in deduped:
                        deduped[key] = item
                if done % 50 == 0 or done == len(cat_urls):
                    print(f"  [expat_mu] {done}/{len(cat_urls)} | unique={len(deduped)}")

    records = list(deduped.values())
    print(f"[expat_mu] total unique scraped: {len(records)}")
    db_path = _resolve_db_path()
    print(f"[expat_mu] target db: {db_path}")
    _merge_into_db(db_path, records, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
