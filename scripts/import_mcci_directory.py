"""Import and enrich Mauritius B2B entities from the public MCCI members directory."""

from __future__ import annotations

import html as html_lib
import json
import os
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

MCCI_URL = "https://www.mcci.org/en/membership/members-directory/"
DEFAULT_DB = Path(os.environ.get("MAU_DB_PATH") or r"C:\Users\deven\AppData\Local\aiDeven\mau.db")
BACKUP_DIR = Path(__file__).resolve().parent.parent / "backups"

_CARD_SPLIT_RE = re.compile(r'<div\s+class="offer"\s+id="offernew">', re.I)
_DISTRICTS = (
    "Port Louis", "Plaines Wilhems", "Pamplemousses", "Riviere du Rempart", "Rivière du Rempart",
    "Flacq", "Grand Port", "Savanne", "Black River", "Riviere Noire", "Rivière Noire", "Moka",
    "Ebene", "Ébène", "Quatre Bornes", "Curepipe", "Beau Bassin", "Rose Hill", "Vacoas",
    "Grand Baie", "Triolet", "Goodlands", "Mahebourg", "Flic en Flac", "Riche Terre", "Pailles",
    "Coromandel", "Phoenix", "Tamarin", "Floreal", "Reduit", "Bagatelle", "Cassis",
)


def _grab(pattern: str, text: str) -> str:
    m = re.search(pattern, text, re.S | re.I)
    if not m:
        return ""
    return html_lib.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(1))).strip())


def _norm_dom(raw: str) -> str:
    d = re.sub(r"^https?://", "", (raw or "").strip().lower()).split("/")[0].replace("www.", "").strip()
    return d if "." in d and " " not in d else ""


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


def parse_mcci_cards(page_html: str) -> list[dict[str, str]]:
    chunks = _CARD_SPLIT_RE.split(page_html)[1:]
    out: list[dict[str, str]] = []
    for chunk in chunks:
        name = _grab(r'<div\s+class="offertxtt">\s*<strong>(.*?)</strong>', chunk)
        if not name:
            continue
        sector = _grab(r'<div\s+class="offercat">(.*?)</div>', chunk)
        year = _grab(r'<b>Year Established\s*</b>\s*<p>(.*?)</p>', chunk)
        lines = _grab(r'<b>Lines\s*</b>\s*<p[^>]*>(.*?)</p>', chunk)
        exec_pep = _grab(r'<div\s+class="offerpep">(.*?)</div>', chunk)
        addr = _grab(r'<div\s+class="offermap">(.*?)</div>', chunk)
        tel_raw = _grab(r'<div\s+class="offertel">(.*?)</div>', chunk)
        email = _grab(r'class="offeremail">(.*?)</a>', chunk).lower()
        web = _grab(r'class="offerweb">(.*?)</a>', chunk)
        dom = _norm_dom(web) or (_norm_dom(email.split("@", 1)[1]) if "@" in email else "")
        phone = _norm_mu_phone(tel_raw)
        if "@" in email and "." not in email.split("@", 1)[1]:
            email = ""
        out.append({
            "legal_name": name,
            "sector": sector,
            "year": year,
            "lines": lines,
            "exec_pep": exec_pep,
            "address": addr,
            "district": _detect_district(addr),
            "phone": phone,
            "email": email,
            "domain": dom,
        })
    return out


def backup_db(db_path: Path) -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    dst = BACKUP_DIR / f"mau_pre_mcci_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    s = sqlite3.connect(str(db_path), timeout=30.0)
    d = sqlite3.connect(str(dst))
    try:
        s.backup(d)
    finally:
        d.close()
        s.close()
    return dst


def main() -> None:
    hdr = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"}
    r = httpx.get(MCCI_URL, timeout=15.0, headers=hdr, follow_redirects=True, verify=False)
    r.raise_for_status()
    members = parse_mcci_cards(r.text)
    print(f"Parsed MCCI members: {len(members)}")

    bak = backup_db(DEFAULT_DB)
    print(f"Backup: {bak}")

    conn = sqlite3.connect(str(DEFAULT_DB), timeout=30.0)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    by_dom: dict[str, dict[str, Any]] = {}
    by_name: dict[str, dict[str, Any]] = {}
    for row in cur.execute("SELECT id, legal_name, domains, emails, phones, district, executive_title, corporate_story FROM entities"):
        d = dict(row)
        for raw_d in _parse_list(d["domains"]):
            nd = _norm_dom(raw_d)
            if nd:
                by_dom[nd] = d
        nn = _norm_name(d["legal_name"])
        if len(nn) >= 4:
            by_name[nn] = d

    before = cur.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    inserted = 0
    merged = 0
    phones_added = 0
    emails_added = 0

    for m in members:
        existing = (by_dom.get(m["domain"]) if m["domain"] else None) or by_name.get(_norm_name(m["legal_name"]))
        story_parts = [p for p in [f"MCCI Member", m["sector"], f"Lines: {m['lines']}" if m["lines"] else "", f"Est: {m['year']}" if m["year"] else "", m["address"]] if p]
        mcci_story = " · ".join(story_parts)

        if existing is not None:
            new_em = _merge_csv(existing["emails"], m["email"])
            new_ph = _merge_csv(existing["phones"], m["phone"])
            new_dom = _merge_csv(existing["domains"], m["domain"])
            if m["phone"] and not _parse_list(existing["phones"]):
                phones_added += 1
            if m["email"] and not _parse_list(existing["emails"]):
                emails_added += 1
            exec_t = (existing["executive_title"] or "").strip() or m["exec_pep"]
            story = (existing["corporate_story"] or "").strip()
            if "MCCI Member" not in story:
                story = f"{story} | {mcci_story}".strip(" |")
            cur.execute(
                "UPDATE entities SET domains=?, emails=?, phones=?, executive_title=?, corporate_story=?, osint_enriched_at=?, enrichment_source='mcci_directory' WHERE id=?",
                (new_dom, new_em, new_ph, exec_t, story, now, existing["id"]),
            )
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
                    m["legal_name"], "", "", 0, m["district"], "", m["phone"], m["domain"], m["email"],
                    "", "", 1 if m["email"] else 0, now, "active", "",
                    now, "", 0.95, "mcci_directory",
                    0, 0, "", "", m["exec_pep"], mcci_story,
                ),
            )
            inserted += 1
            if m["phone"]:
                phones_added += 1
            if m["email"]:
                emails_added += 1

    conn.commit()
    after = cur.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
    integ = cur.execute("PRAGMA integrity_check").fetchone()[0]
    tot_ph = cur.execute("SELECT COUNT(*) FROM entities WHERE TRIM(COALESCE(phones,'')) NOT IN ('','[]')").fetchone()[0]
    tot_em = cur.execute("SELECT COUNT(*) FROM entities WHERE TRIM(COALESCE(emails,'')) NOT IN ('','[]')").fetchone()[0]
    conn.close()

    print(f"entities: {before} -> {after} (inserted={inserted}, merged={merged})")
    print(f"New phones added/inserted: {phones_added} | New emails added/inserted: {emails_added}")
    print(f"Total entities with phone: {tot_ph}/{after} ({tot_ph/after*100:.1f}%) | with email: {tot_em}/{after} ({tot_em/after*100:.1f}%)")
    print(f"integrity_check: {integ}")
    assert integ == "ok"


if __name__ == "__main__":
    main()
