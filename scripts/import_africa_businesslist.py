"""Import verified African B2B companies from open BusinessList directories into international_entities."""

from __future__ import annotations

import argparse
import html as html_lib
import os
import re
import sqlite3
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

DEFAULT_DB = Path(os.environ.get("MAU_DB_PATH") or r"C:\Users\deven\AppData\Local\aiDeven\mau.db")
BACKUP_DIR = Path(__file__).resolve().parent.parent / "backups"

SOURCES = [
    ("Kenya",      "254", "https://www.businesslist.co.ke"),
    ("Nigeria",    "234", "https://www.businesslist.com.ng"),
    ("Zambia",     "260", "https://www.zambiayp.com"),
    ("Zimbabwe",   "263", "https://www.zimbabweyp.com"),
    ("Ethiopia",   "251", "https://www.ethyp.com"),
    ("Namibia",    "264", "https://www.namibiayp.com"),
    ("Rwanda",     "250", "https://www.rwandayp.com"),
    ("Seychelles", "248", "https://www.seychellesyp.com"),
]
_CARD_SPLIT_RE = re.compile(r'<div\s+class="company\b', re.I)


def _clean(raw: str) -> str:
    return html_lib.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw or "")).strip())


def _norm_name(raw: str) -> str:
    s = re.sub(r"\b(ltd|limited|co\.?|company|plc|inc|corp|holdings|group|enterprises|kenya|nigeria)\b", "", (raw or "").lower())
    return re.sub(r"[^a-z0-9]+", "", s)


def _norm_phone(raw: str, cc: str) -> str:
    d = re.sub(r"\D+", "", raw or "")
    if len(d) < 7:
        return ""
    if d.startswith("00"):
        d = d[2:]
    if d.startswith("0") and len(d) in (10, 11):
        d = cc + d[1:]
    elif not d.startswith(cc) and len(d) in (9, 10):
        d = cc + d
    return f"+{d}" if 9 <= len(d) <= 15 else ""


def _parse_page(page_html: str, cat_slug: str, country: str, cc: str) -> list[dict[str, str]]:
    sector = re.sub(r"^/(?:category|location)/", "", cat_slug).replace("-", " ").title()
    out: list[dict[str, str]] = []
    for chunk in _CARD_SPLIT_RE.split(page_html)[1:]:
        nm_m = re.search(r'<h3><a\s+href="(/company/\d+/[^"]+)"[^>]*>(.*?)</a></h3>', chunk, re.S | re.I)
        if not nm_m:
            continue
        cid = f"{country}:{nm_m.group(1)}"
        name = _clean(nm_m.group(2))
        if not name or len(name) < 2:
            continue
        addr_m = re.search(r'<div\s+class="address">(.*?)</div>', chunk, re.S | re.I)
        addr = _clean(addr_m.group(1)) if addr_m else ""
        ph_m = re.search(r'fa-phone[^>]*></i><span><b>([^<]+)</b>', chunk, re.S | re.I)
        phone = _norm_phone(ph_m.group(1), cc) if ph_m else ""
        yr_m = re.search(r'fa-calendar[^>]*></i><span>(\d{4})</span>', chunk, re.S | re.I)
        year = yr_m.group(1) if yr_m else ""
        tg_m = re.search(r'<div\s+class="tagline">(.*?)</div>', chunk, re.S | re.I)
        tagline = _clean(tg_m.group(1)) if tg_m else ""
        out.append({
            "cid": cid,
            "legal_name": name,
            "country": country,
            "phone": phone,
            "address": addr,
            "sector": sector,
            "year": year,
            "tagline": tagline,
        })
    return out


def _fetch_cat(base_url: str, cat_slug: str, country: str, cc: str, max_pages: int, headers: dict[str, str]) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    try:
        with httpx.Client(timeout=8.0, headers=headers, follow_redirects=True, verify=False) as client:
            r = client.get(f"{base_url}{cat_slug}")
            if r.status_code != 200:
                return items
            items.extend(_parse_page(r.text, cat_slug, country, cc))
            if max_pages <= 1:
                return items
            esc = re.escape(cat_slug)
            nums = [int(n) for n in re.findall(rf'href="{esc}/(\d+)"', r.text)]
            last = min(max(nums) if nums else 1, max_pages)
            for pg in range(2, last + 1):
                rp = client.get(f"{base_url}{cat_slug}/{pg}")
                if rp.status_code != 200:
                    break
                batch = _parse_page(rp.text, cat_slug, country, cc)
                if not batch:
                    break
                items.extend(batch)
    except Exception:
        pass
    return items


def backup_db(db_path: Path) -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    dst = BACKUP_DIR / f"mau_pre_africa_b2b_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    s = sqlite3.connect(str(db_path), timeout=30.0)
    d = sqlite3.connect(str(dst))
    try:
        s.backup(d)
    finally:
        d.close()
        s.close()
    return dst


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    ap.add_argument("--max-pages", type=int, default=2)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--countries", type=str, default="", help="Comma-separated filter (e.g. Zambia,Zimbabwe)")
    args = ap.parse_args()

    wanted = {c.strip().lower() for c in args.countries.split(",") if c.strip()}
    active_sources = [s for s in SOURCES if not wanted or s[0].lower() in wanted]

    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"}
    unique: dict[str, dict[str, str]] = {}

    for country, cc, base_url in active_sources:
        idx = httpx.get(f"{base_url}/browse-business-directory", timeout=12.0, headers=headers, follow_redirects=True, verify=False)
        if idx.status_code != 200:
            print(f"[{country}] skipped HTTP {idx.status_code}", flush=True)
            continue
        cats = sorted(set(re.findall(r'href="(/category/[^"]+)"', idx.text)))
        print(f"[{country}] categories queued: {len(cats)} (max_pages={args.max_pages})", flush=True)
        scanned = 0
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futs = [pool.submit(_fetch_cat, base_url, c, country, cc, args.max_pages, headers) for c in cats]
            for fut in as_completed(futs):
                scanned += 1
                for item in fut.result():
                    k = item["cid"]
                    if k not in unique:
                        unique[k] = item
                    elif not unique[k]["phone"] and item["phone"]:
                        unique[k]["phone"] = item["phone"]
                if scanned % 100 == 0 or scanned == len(cats):
                    print(f"  [{country}] {scanned}/{len(cats)} | total unique={len(unique)}", flush=True)

    bak = backup_db(args.db)
    print(f"Backup: {bak}", flush=True)

    conn = sqlite3.connect(str(args.db), timeout=30.0)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    intl_before = cur.execute("SELECT COUNT(*) FROM international_entities").fetchone()[0]
    ent_before = cur.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
    existing_intl = {_norm_name(r["legal_name"]) for r in cur.execute("SELECT legal_name FROM international_entities")}
    existing_mu = {_norm_name(r["legal_name"]) for r in cur.execute("SELECT legal_name FROM entities")}

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    inserted_intl = 0
    inserted_mu = 0
    skipped = 0

    for item in unique.values():
        nn = _norm_name(item["legal_name"])
        is_mu = item["phone"].startswith("+230") or "mauritius" in item["address"].lower()
        story = " · ".join(p for p in [f"BusinessList {item['country']}", item["sector"], f"Est: {item['year']}" if item["year"] else "", item["address"], item["tagline"]] if p)
        if is_mu:
            if nn in existing_mu:
                skipped += 1
                continue
            cur.execute(
                "INSERT INTO entities (legal_name, brn, vat_no, is_vat_active, district, conglomerate, phones, domains, emails, "
                "whatsapp, social_links, mx_valid, enriched_at, lifecycle_status, breach_exposure_json, osint_enriched_at, "
                "remediation_status, enrichment_confidence, enrichment_source, breach_exposed_flag, manual_lock, last_remediated_at, "
                "osint_audit_log, executive_title, corporate_story) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (item["legal_name"], "", "", 0, "Port Louis", "", item["phone"], "", "", "", "", 0, now, "active", "", now, "pending", 0.85, "africa_businesslist", 0, 0, "", "", "", story),
            )
            existing_mu.add(nn)
            inserted_mu += 1
        else:
            if nn in existing_intl:
                skipped += 1
                continue
            cur.execute(
                "INSERT INTO international_entities (legal_name, brn, vat_no, is_vat_active, district, conglomerate, phones, domains, emails, "
                "whatsapp, social_links, mx_valid, enriched_at, lifecycle_status, breach_exposure_json, osint_enriched_at, "
                "remediation_status, enrichment_confidence, enrichment_source, breach_exposed_flag, manual_lock, last_remediated_at, "
                "osint_audit_log, executive_title, corporate_story) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (item["legal_name"], "", "", 0, item["country"], "", item["phone"], "", "", "", "", 0, now, "active", "", now, "pending", 0.85, f"businesslist_{item['country'].lower()}", 0, 0, "", "", "", story),
            )
            existing_intl.add(nn)
            inserted_intl += 1

    conn.commit()
    intl_after = cur.execute("SELECT COUNT(*) FROM international_entities").fetchone()[0]
    ent_after = cur.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
    integ = cur.execute("PRAGMA integrity_check").fetchone()[0]
    conn.close()

    print(f"international_entities: {intl_before} -> {intl_after} (inserted={inserted_intl})")
    print(f"entities (MU caught): {ent_before} -> {ent_after} (inserted={inserted_mu})")
    print(f"skipped dupes: {skipped} | integrity_check: {integ}")
    assert integ == "ok"


if __name__ == "__main__":
    main()
