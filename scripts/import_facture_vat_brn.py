"""Crawl public facture.mu/directory (MRA VAT registry) into mra_vat_registry and enrich entities BRN/VAT."""

from __future__ import annotations

import argparse
import html as html_lib
import os
import re
import sqlite3
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import httpx

BASE_URL = "https://www.facture.mu/directory"
DEFAULT_DB = Path(os.environ.get("MAU_DB_PATH") or r"C:\Users\deven\AppData\Local\aiDeven\mau.db")
BACKUP_DIR = Path(__file__).resolve().parent.parent / "backups"

_CARD_RE = re.compile(
    r'<a[^>]*href="(/directory/company/([^"]+))"[^>]*>.*?'
    r'<p[^>]*>(.*?)</p>.*?'
    r'>([CIF]\d{8})<.*?'
    r'>(\d{7,9})<',
    re.S | re.I,
)


def _clean(raw: str) -> str:
    return html_lib.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw or "")).strip())


def _norm_name(raw: str) -> str:
    s = re.sub(
        r"\b(ltd|limited|ltee|ltée|co\.?|company|mauritius|the|group|holdings|corp|inc|plc|sas|sarl|ste|societe)\b",
        "",
        (raw or "").lower(),
    )
    return re.sub(r"[^a-z0-9]+", "", s)


def _fetch_page(pg: int, headers: dict[str, str]) -> list[tuple[str, str, str, str]]:
    try:
        r = httpx.get(f"{BASE_URL}?page={pg}", timeout=10.0, headers=headers, follow_redirects=True, verify=False)
        if r.status_code != 200:
            return []
        rows: list[tuple[str, str, str, str]] = []
        for m in _CARD_RE.finditer(r.text):
            slug = m.group(2).strip()
            name = _clean(m.group(3))
            brn = m.group(4).strip().upper()
            vat = m.group(5).strip()
            if name and brn and vat:
                rows.append((name, brn, vat, slug))
        return rows
    except Exception:
        return []


def backup_db(db_path: Path) -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    dst = BACKUP_DIR / f"mau_pre_facture_vat_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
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
    ap.add_argument("--max-pages", type=int, default=1450)
    ap.add_argument("--workers", type=int, default=16)
    args = ap.parse_args()

    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"}
    registry: dict[str, tuple[str, str, str, str]] = {}
    scanned = 0
    empty_pages = 0

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(_fetch_page, pg, headers) for pg in range(1, args.max_pages + 1)]
        for fut in as_completed(futs):
            scanned += 1
            batch = fut.result()
            if not batch:
                empty_pages += 1
            for name, brn, vat, slug in batch:
                registry[brn] = (name, brn, vat, slug)
            if scanned % 200 == 0 or scanned == args.max_pages:
                print(f"  Progress: {scanned}/{args.max_pages} pages | unique BRNs={len(registry)} | empty={empty_pages}", flush=True)

    bak = backup_db(args.db)
    print(f"Backup: {bak}", flush=True)

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(str(args.db), timeout=30.0)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.execute(
        "CREATE TABLE IF NOT EXISTS mra_vat_registry ("
        "brn TEXT PRIMARY KEY, "
        "legal_name TEXT NOT NULL, "
        "vat_no TEXT NOT NULL, "
        "slug TEXT, "
        "norm_name TEXT, "
        "imported_at TEXT"
        ")"
    )
    cur.execute("CREATE INDEX IF NOT EXISTS idx_mra_vat_norm ON mra_vat_registry(norm_name)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_mra_vat_no ON mra_vat_registry(vat_no)")

    cur.executemany(
        "INSERT OR REPLACE INTO mra_vat_registry (brn, legal_name, vat_no, slug, norm_name, imported_at) VALUES (?,?,?,?,?,?)",
        [(brn, name, vat, slug, _norm_name(name), now) for name, brn, vat, slug in registry.values()],
    )
    reg_total = cur.execute("SELECT COUNT(*) FROM mra_vat_registry").fetchone()[0]

    # Build lookup by normalized name (only unique non-ambiguous names >= 5 chars!)
    by_norm: dict[str, list[tuple[str, str]]] = {}
    for name, brn, vat, _ in registry.values():
        nn = _norm_name(name)
        if len(nn) >= 5:
            by_norm.setdefault(nn, []).append((brn, vat))
    unique_norm = {nn: vals[0] for nn, vals in by_norm.items() if len(vals) == 1}

    matched_ent = 0
    for r in cur.execute("SELECT id, legal_name, brn, vat_no FROM entities").fetchall():
        if (r["brn"] or "").strip() and (r["vat_no"] or "").strip():
            continue
        hit = unique_norm.get(_norm_name(r["legal_name"]))
        if not hit:
            continue
        brn, vat = hit
        cur.execute(
            "UPDATE entities SET brn=COALESCE(NULLIF(TRIM(brn),''), ?), "
            "vat_no=COALESCE(NULLIF(TRIM(vat_no),''), ?), is_vat_active=1 WHERE id=?",
            (brn, vat, r["id"]),
        )
        matched_ent += 1

    conn.commit()
    ent_brn = cur.execute("SELECT COUNT(*) FROM entities WHERE TRIM(COALESCE(brn,'')) != ''").fetchone()[0]
    ent_vat = cur.execute("SELECT COUNT(*) FROM entities WHERE TRIM(COALESCE(vat_no,'')) != ''").fetchone()[0]
    ent_tot = cur.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
    integ = cur.execute("PRAGMA integrity_check").fetchone()[0]
    conn.close()

    print(f"mra_vat_registry total: {reg_total}")
    print(f"Matched & enriched entities with official BRN+VAT: +{matched_ent}")
    print(f"entities BRN filled: {ent_brn}/{ent_tot} ({ent_brn/ent_tot*100:.1f}%) | VAT filled: {ent_vat}/{ent_tot} ({ent_vat/ent_tot*100:.1f}%)")
    print(f"integrity_check: {integ}")
    assert integ == "ok"


if __name__ == "__main__":
    main()
