"""Import and enrich Mauritius B2B entities from public yelo.mu categories."""

from __future__ import annotations

import argparse
import html as html_lib
import json
import os
import re
import sqlite3
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

BASE_URL = "https://www.yelo.mu"
DEFAULT_DB = Path(os.environ.get("MAU_DB_PATH") or r"C:\Users\deven\AppData\Local\aiDeven\mau.db")
BACKUP_DIR = Path(__file__).resolve().parent.parent / "backups"

_CARD_SPLIT_RE = re.compile(r'<div\s+class="company\b', re.I)
_DISTRICTS = (
    "Port Louis", "Plaines Wilhems", "Pamplemousses", "Riviere du Rempart", "Rivière du Rempart",
    "Flacq", "Grand Port", "Savanne", "Black River", "Riviere Noire", "Rivière Noire", "Moka",
    "Ebene", "Ébène", "Quatre Bornes", "Curepipe", "Beau Bassin", "Rose Hill", "Vacoas",
    "Grand Baie", "Triolet", "Goodlands", "Mahebourg", "Flic en Flac", "Riche Terre", "Pailles",
    "Coromandel", "Phoenix", "Tamarin", "Floreal", "Reduit", "Bagatelle", "Cassis",
)


def _clean(raw: str) -> str:
    return html_lib.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw or "")).strip())


def _norm_name(raw: str) -> str:
    s = re.sub(r"\b(ltd|limited|co\.?|company|mauritius|the|group|holdings|corp|inc|plc)\b", "", (raw or "").lower())
    return re.sub(r"[^a-z0-9]+", "", s)


def _norm_mu_phone(raw: str) -> str:
    d = re.sub(r"\D+", "", raw or "")
    if d.startswith("00230"):
        d = d[5:]
    elif d.startswith("230") and len(d) >= 10:
        d = d[3:]
    if len(d) == 8 and d[0] == "5":
        return f"+230 {d}"
    if len(d) == 7 and d[0] in "2468":
        return f"+230 {d}"
    return ""


def _detect_district(addr: str) -> str:
    low = (addr or "").lower()
    for d in _DISTRICTS:
        if d.lower() in low:
            return d
    return "Port Louis"


def _parse_list(val: Any) -> list[str]:
    if not val:
        return []
    txt = str(val).strip()
    if txt.startswith("["):
        try:
            arr = json.loads(txt)
            if isinstance(arr, list):
                return [str(x).strip() for x in arr if str(x).strip()]
        except Exception:
            pass
    return [x.strip() for x in re.split(r"[,;\n]+", txt) if x.strip()]


def _merge_csv(existing: Any, addition: str) -> str:
    cur = _parse_list(existing)
    seen = {re.sub(r"\s+", "", x.lower()) for x in cur}
    for cand in _parse_list(addition):
        k = re.sub(r"\s+", "", cand.lower())
        if k not in seen:
            cur.append(cand)
            seen.add(k)
    return ", ".join(cur)


def parse_category_page(page_html: str, cat_slug: str) -> list[dict[str, str]]:
    sector = re.sub(r"^/(?:category|location)/", "", cat_slug).replace("-mauritius", "").replace("-", " ").title()
    out: list[dict[str, str]] = []
    for chunk in _CARD_SPLIT_RE.split(page_html)[1:]:
        nm_m = re.search(r'<h3><a\s+href="(/company/\d+/[^"]+)"[^>]*>(.*?)</a></h3>', chunk, re.S | re.I)
        if not nm_m:
            continue
        cid = nm_m.group(1)
        name = _clean(nm_m.group(2))
        if not name or len(name) < 2:
            continue
        addr_m = re.search(r'<div\s+class="address">(.*?)</div>', chunk, re.S | re.I)
        addr = _clean(addr_m.group(1)) if addr_m else ""
        ph_m = re.search(r'fa-phone[^>]*></i><span><b>([^<]+)</b>', chunk, re.S | re.I)
        phone = _norm_mu_phone(ph_m.group(1)) if ph_m else ""
        yr_m = re.search(r'fa-calendar[^>]*></i><span>(\d{4})</span>', chunk, re.S | re.I)
        year = yr_m.group(1) if yr_m else ""
        tg_m = re.search(r'<div\s+class="tagline">(.*?)</div>', chunk, re.S | re.I)
        tagline = _clean(tg_m.group(1)) if tg_m else ""
        out.append({
            "cid": cid,
            "legal_name": name,
            "phone": phone,
            "address": addr,
            "district": _detect_district(addr),
            "sector": sector,
            "year": year,
            "tagline": tagline,
        })
    return out


def fetch_cat_all_pages(cat_slug: str, headers: dict[str, str], paginate: bool = False, max_pages: int = 50) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    try:
        with httpx.Client(timeout=8.0, headers=headers, follow_redirects=True, verify=False) as client:
            r = client.get(f"{BASE_URL}{cat_slug}")
            if r.status_code != 200:
                return items
            items.extend(parse_category_page(r.text, cat_slug))
            if not paginate:
                return items
            # Discover max page number from pagination links like /category/<slug>/45
            esc = re.escape(cat_slug)
            nums = [int(n) for n in re.findall(rf'href="{esc}/(\d+)"', r.text)]
            last_page = min(max(nums) if nums else 1, max_pages)
            for pg in range(2, last_page + 1):
                rp = client.get(f"{BASE_URL}{cat_slug}/{pg}")
                if rp.status_code != 200:
                    break
                batch = parse_category_page(rp.text, cat_slug)
                if not batch:
                    break
                items.extend(batch)
    except Exception:
        pass
    return items


def backup_db(db_path: Path) -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    dst = BACKUP_DIR / f"mau_pre_yelo_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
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
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--limit-cats", type=int, default=0)
    ap.add_argument("--paginate", action="store_true", help="Follow page 2..N for every category/location")
    ap.add_argument("--locations", action="store_true", help="Crawl /browse-business-cities (84 locations) instead of categories")
    ap.add_argument("--max-pages", type=int, default=50)
    args = ap.parse_args()

    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"}
    index_path = "/browse-business-cities" if args.locations else "/browse-business-directory"
    link_pat = r'href="(/location/[^"]+)"' if args.locations else r'href="(/category/[^"]+)"'
    idx = httpx.get(f"{BASE_URL}{index_path}", timeout=12.0, headers=headers, follow_redirects=True, verify=False)
    idx.raise_for_status()
    cats = sorted(set(re.findall(link_pat, idx.text)))
    if args.limit_cats > 0:
        cats = cats[: args.limit_cats]
    label = "Locations" if args.locations else "Categories"
    print(f"{label} queued: {len(cats)} (workers={args.workers}, paginate={args.paginate}, max_pages={args.max_pages})", flush=True)

    unique: dict[str, dict[str, str]] = {}
    scanned = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(fetch_cat_all_pages, c, headers, args.paginate, args.max_pages) for c in cats]
        for fut in as_completed(futs):
            scanned += 1
            for item in fut.result():
                key = item["cid"]
                if key not in unique:
                    unique[key] = item
                elif not unique[key]["phone"] and item["phone"]:
                    unique[key]["phone"] = item["phone"]
            if scanned % 60 == 0 or scanned == len(cats):
                print(f"  Progress: {scanned}/{len(cats)} cats | unique businesses={len(unique)}", flush=True)

    bak = backup_db(args.db)
    print(f"Backup: {bak}", flush=True)

    conn = sqlite3.connect(str(args.db), timeout=30.0)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    by_name: dict[str, dict[str, Any]] = {}
    for row in cur.execute("SELECT id, legal_name, phones, corporate_story FROM entities"):
        d = dict(row)
        nn = _norm_name(d["legal_name"])
        if len(nn) >= 4:
            by_name[nn] = d

    before = cur.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    inserted = 0
    merged = 0
    phones_added = 0

    for item in unique.values():
        nn = _norm_name(item["legal_name"])
        existing = by_name.get(nn) if len(nn) >= 4 else None
        story_parts = [p for p in ["Yelo.mu", item["sector"], f"Est: {item['year']}" if item["year"] else "", item["address"], item["tagline"]] if p]
        y_story = " · ".join(story_parts)

        if existing is not None:
            new_ph = _merge_csv(existing["phones"], item["phone"])
            if item["phone"] and not _parse_list(existing["phones"]):
                phones_added += 1
            story = (existing["corporate_story"] or "").strip()
            if "Yelo.mu" not in story:
                story = f"{story} | {y_story}".strip(" |")
            cur.execute(
                "UPDATE entities SET phones=?, corporate_story=?, osint_enriched_at=?, enrichment_source='yelo_mu' WHERE id=?",
                (new_ph, story, now, existing["id"]),
            )
            existing["phones"] = new_ph
            merged += 1
        else:
            cur.execute(
                "INSERT INTO entities ("
                "legal_name, brn, vat_no, is_vat_active, district, conglomerate, phones, domains, emails, "
                "whatsapp, social_links, mx_valid, enriched_at, lifecycle_status, breach_exposure_json, "
                "osint_enriched_at, remediation_status, enrichment_confidence, enrichment_source, "
                "breach_exposed_flag, manual_lock, last_remediated_at, osint_audit_log, executive_title, corporate_story"
                ") VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    item["legal_name"], "", "", 0, item["district"], "", item["phone"], "", "",
                    "", "", 0, now, "active", "",
                    now, "pending", 0.9, "yelo_mu",
                    0, 0, "", "", "", y_story,
                ),
            )
            if len(nn) >= 4:
                by_name[nn] = {"id": cur.lastrowid, "legal_name": item["legal_name"], "phones": item["phone"], "corporate_story": y_story}
            inserted += 1
            if item["phone"]:
                phones_added += 1

    conn.commit()
    after = cur.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
    tot_ph = cur.execute("SELECT COUNT(*) FROM entities WHERE TRIM(COALESCE(phones,'')) NOT IN ('','[]')").fetchone()[0]
    integ = cur.execute("PRAGMA integrity_check").fetchone()[0]
    conn.close()

    print(f"entities: {before} -> {after} (inserted={inserted}, merged={merged})")
    print(f"New phones added/inserted: {phones_added}")
    print(f"Total entities with phone: {tot_ph}/{after} ({tot_ph/after*100:.1f}%)")
    print(f"integrity_check: {integ}")
    assert integ == "ok"


if __name__ == "__main__":
    main()
