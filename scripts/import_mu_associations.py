"""Import Mauritius members from Mauritius Finance, MBA, and AHRIM into entities."""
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
    "mauritiusfinance.com", "mba.mu", "ahrim.mu", "constantcontact.com", "artover.com",
    "google.com", "gstatic.com", "googleapis.com", "w3.org", "schema.org", "gmpg.org",
    "facebook.com", "instagram.com", "linkedin.com", "twitter.com", "x.com", "youtube.com",
    "tiktok.com", "wa.me", "whatsapp.com", "wordpress.org", "gravatar.com", "wpengine.com",
)
SOCIAL_IGNORE = ("mauritiusfinancemf", "mbamauritius", "ahrimmauritius")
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


def _norm_mu_phone(raw: str) -> str:
    digits = re.sub(r"\D+", "", raw or "")
    if digits.startswith("230") and len(digits) in (10, 11):
        digits = digits[3:]
    return f"+230 {digits}" if len(digits) in (7, 8) else ""


def _phone_key(phone: str) -> str:
    d = re.sub(r"\D+", "", phone or "")
    if d.startswith("230") and len(d) in (10, 11):
        return d[3:]
    return d[-8:] if len(d) >= 8 else d


def _root_domain(val: str) -> str:
    host = (urlparse(val).hostname or val or "").lower().removeprefix("www.")
    return host if "." in host and len(host) <= 80 else ""


def _extract_contacts(html: str) -> tuple[str, str, str, str]:
    phones: list[str] = []
    for raw_tel in re.findall(r'href="tel:([^"]+)"', html):
        p = _norm_mu_phone(raw_tel)
        if p and p not in phones:
            phones.append(p)

    emails: list[str] = []
    for raw_mail in re.findall(r'href="mailto:([^"?]+)', html, re.I):
        em = raw_mail.strip().lower()
        if "@" in em and not any(x in em for x in ("mauritiusfinance.com", "mba.mu", "ahrim.mu")):
            if em not in emails:
                emails.append(em)

    domains: list[str] = []
    socials: list[str] = []
    for href in re.findall(r'href="(https?://[^"]+)"', html):
        low = href.lower()
        if any(si in low for si in SOCIAL_IGNORE):
            continue
        if any(sd in low for sd in SOCIAL_DOMAINS):
            if href not in socials and len(socials) < 4:
                socials.append(href)
            continue
        if any(ig in low for ig in IGNORE_DOMAINS):
            continue
        rd = _root_domain(href)
        if rd and rd not in domains:
            domains.append(rd)

    return "; ".join(phones[:3]), "; ".join(emails[:3]), "; ".join(domains[:2]), "; ".join(socials[:4])


def _fetch_profile(client: httpx.Client, url: str, source: str) -> dict | None:
    try:
        r = client.get(url, timeout=18, follow_redirects=True)
        if r.status_code != 200:
            return None
        html = r.text
        m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
        name = _clean_text(m_h1.group(1)) if m_h1 else ""
        if not name or len(name) < 2 or name.lower() in ("business directory", "members", "suppliers directory"):
            return None
        phones, emails, domains, socials = _extract_contacts(html)
        return {
            "legal_name": name[:200],
            "phones": phones,
            "emails": emails,
            "domains": domains,
            "social_links": socials,
            "source": source,
        }
    except Exception:
        return None


def _collect_mf_urls(client: httpx.Client) -> list[str]:
    urls: set[str] = set()
    for page in range(1, 25):
        u = (
            "https://mauritiusfinance.com/businessdirectory/?sort_by=post_title_asc"
            if page == 1
            else f"https://mauritiusfinance.com/businessdirectory/page/{page}/?sort_by=post_title_asc"
        )
        try:
            r = client.get(u, timeout=18)
            if r.status_code != 200:
                break
            found = re.findall(r'href="(https://mauritiusfinance\.com/businessdirectory/(?!page/)[^"?#]+/)"', r.text)
            new_found = [f for f in found if f not in urls]
            if not new_found:
                break
            urls.update(new_found)
        except Exception:
            break
    return sorted(urls)


def _collect_mba_urls(client: httpx.Client) -> list[str]:
    try:
        r = client.get("https://mba.mu/mba-members/", timeout=18)
        if r.status_code != 200:
            return []
        return sorted(set(re.findall(r'href="(https://mba\.mu/mba-members/[^"?#]+/)"', r.text)))
    except Exception:
        return []


def _collect_ahrim_urls(client: httpx.Client) -> list[str]:
    urls: set[str] = set()
    for page in range(1, 60):
        u = (
            "https://www.ahrim.mu/business-directory/?wpbdp_view=all_listings"
            if page == 1
            else f"https://www.ahrim.mu/business-directory/page/{page}/?wpbdp_view=all_listings"
        )
        try:
            r = client.get(u, timeout=18)
            if r.status_code != 200:
                break
            found = re.findall(r'href="(https://www\.ahrim\.mu/suppliers-directory/\d+/[^"?#]+/)"', r.text)
            new_found = [f for f in found if f not in urls]
            if not new_found:
                break
            urls.update(new_found)
        except Exception:
            break
    return sorted(urls)


def _backup_db(db_path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    bdir = ROOT / "backups"
    bdir.mkdir(parents=True, exist_ok=True)
    dest = bdir / f"mau_pre_assoc_{ts}.db"
    shutil.copy2(db_path, dest)
    return dest


def _merge_into_db(db_path: Path, records: list[dict]) -> None:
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
            if rd and rd not in by_domain:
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
                sets = ", ".join(f"{k}=?" for k in updates) + ", enriched_at=?"
                conn.execute(f"UPDATE entities SET {sets} WHERE id=?", list(updates.values()) + [now_iso, eid])
            else:
                skipped += 1
        else:
            inserted += 1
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

    conn.commit()
    after_total = conn.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
    integ = conn.execute("PRAGMA integrity_check").fetchone()[0]
    conn.close()
    print(f"entities: {before_total} -> {after_total} (inserted={inserted}, merged={merged}, fields_filled={fields_filled}, skipped={skipped})")
    print(f"integrity_check: {integ}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=14)
    args = ap.parse_args()

    limits = httpx.Limits(max_connections=args.workers, max_keepalive_connections=args.workers)
    records: list[dict] = []
    with httpx.Client(headers=HEADERS, limits=limits, timeout=20, follow_redirects=True) as client:
        mf_urls = _collect_mf_urls(client)
        mba_urls = _collect_mba_urls(client)
        ahrim_urls = _collect_ahrim_urls(client)
        print(f"[assoc] mf={len(mf_urls)} | mba={len(mba_urls)} | ahrim={len(ahrim_urls)}")

        jobs = [(u, "mauritius_finance") for u in mf_urls]
        jobs += [(u, "mba_mu") for u in mba_urls]
        jobs += [(u, "ahrim_mu") for u in ahrim_urls]

        done = 0
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = [ex.submit(_fetch_profile, client, u, src) for u, src in jobs]
            for fut in as_completed(futs):
                done += 1
                item = fut.result()
                if item:
                    records.append(item)
                if done % 100 == 0 or done == len(futs):
                    print(f"  [assoc] {done}/{len(futs)} | parsed={len(records)}")

    by_src: dict[str, int] = {}
    for r in records:
        by_src[r["source"]] = by_src.get(r["source"], 0) + 1
    print(
        f"[assoc] total={len(records)} by_src={by_src} | "
        f"domains={sum(1 for r in records if r['domains'])} "
        f"phones={sum(1 for r in records if r['phones'])} "
        f"emails={sum(1 for r in records if r['emails'])}"
    )
    _merge_into_db(_resolve_db_path(), records)


if __name__ == "__main__":
    main()
