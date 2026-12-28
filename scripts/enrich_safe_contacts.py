"""Idempotent bidirectional backfill for safe_contacts <-> entities/threads (+ optional Google Contacts CSV)."""
from __future__ import annotations

import argparse
import csv
import os
import re
import sqlite3
from collections import defaultdict
from datetime import datetime
from pathlib import Path

DEFAULT_DB = Path(os.environ.get("MAU_DB_PATH") or r"C:\Users\deven\AppData\Local\aiDeven\mau.db")
BACKUP_DIR = Path(__file__).resolve().parent.parent / "backups"

_EMAIL_RE = re.compile(r"[,;\s|]+")
_PHONE_SPLIT_RE = re.compile(r"[,;/|]+")


def split_emails(val: str | None) -> list[str]:
    if not val:
        return []
    return [e.strip().lower() for e in _EMAIL_RE.split(str(val)) if "@" in e and "." in e]


def norm_phone(val: str | None) -> str:
    if not val:
        return ""
    d = re.sub(r"\D+", "", str(val))
    if len(d) < 7:
        return ""
    if d.startswith("230") and len(d) >= 10:
        d = d[3:]
    return d[-8:] if len(d) >= 8 else d


def split_phones(val: str | None) -> list[str]:
    if not val:
        return []
    out: list[str] = []
    for part in _PHONE_SPLIT_RE.split(str(val)):
        p = norm_phone(part)
        if p:
            out.append(p)
    return out


def backup_db(db_path: Path, tag: str = "safe_backfill") -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    dst = BACKUP_DIR / f"mau_pre_{tag}_{ts}.db"
    src_conn = sqlite3.connect(str(db_path), timeout=30.0)
    dst_conn = sqlite3.connect(str(dst))
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()
    return dst


def run_db_backfill(conn: sqlite3.Connection, dry_run: bool = False) -> dict[str, int]:
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    stats = {"domains_derived": 0, "sc_phone_from_ent": 0, "sc_email_from_ent": 0, "sc_name_from_threads": 0, "ent_email_from_sc": 0}

    # 1. Derive missing email_domain from email inside safe_contacts
    dom_rows = cur.execute(
        "SELECT id, email FROM safe_contacts WHERE TRIM(COALESCE(email_domain,''))='' AND email LIKE '%@%.%'"
    ).fetchall()
    for r in dom_rows:
        em = split_emails(r["email"])
        if not em:
            continue
        dom = em[0].split("@", 1)[1].strip().lower()
        if dom:
            stats["domains_derived"] += 1
            if not dry_run:
                cur.execute("UPDATE safe_contacts SET email_domain=? WHERE id=?", (dom, r["id"]))

    # Index safe_contacts for exact bidirectional matches
    sc_rows = cur.execute("SELECT id, first_name, last_name, email, alt_emails, phone, alt_phones FROM safe_contacts").fetchall()
    sc_by_id = {r["id"]: dict(r) for r in sc_rows}
    sc_by_email: dict[str, list[int]] = defaultdict(list)
    sc_by_phone: dict[str, list[int]] = defaultdict(list)
    for r in sc_rows:
        for e in set(split_emails(r["email"]) + split_emails(r["alt_emails"])):
            sc_by_email[e].append(r["id"])
        for p in set(split_phones(r["phone"]) + split_phones(r["alt_phones"])):
            sc_by_phone[p].append(r["id"])

    # 2. entities <-> safe_contacts (exact email/phone matches only)
    for ent in cur.execute("SELECT id, legal_name, emails, phones, whatsapp FROM entities").fetchall():
        es = split_emails(ent["emails"])
        ps = split_phones(ent["phones"]) + split_phones(ent["whatsapp"])
        matched = {sid for e in es for sid in sc_by_email.get(e, ())} | {sid for p in ps for sid in sc_by_phone.get(p, ())}
        if not matched:
            continue

        # entities -> safe_contacts
        for sid in sorted(matched):
            sc = sc_by_id[sid]
            if not (sc["phone"] or "").strip() and ps:
                stats["sc_phone_from_ent"] += 1
                sc["phone"] = ps[0]
                if not dry_run:
                    cur.execute("UPDATE safe_contacts SET phone=? WHERE id=?", (ps[0], sid))
            if not (sc["email"] or "").strip() and es:
                stats["sc_email_from_ent"] += 1
                sc["email"] = es[0]
                dom = es[0].split("@", 1)[1]
                if not dry_run:
                    cur.execute("UPDATE safe_contacts SET email=?, email_domain=COALESCE(NULLIF(TRIM(email_domain),''), ?) WHERE id=?", (es[0], dom, sid))

        # safe_contacts -> entities (only fill missing email)
        if not es:
            cand_emails = sorted({e for sid in matched for e in split_emails(sc_by_id[sid]["email"]) + split_emails(sc_by_id[sid]["alt_emails"])})
            if cand_emails:
                stats["ent_email_from_sc"] += 1
                if not dry_run:
                    cur.execute("UPDATE entities SET emails=? WHERE id=?", (", ".join(cand_emails), ent["id"]))

    # 3. threads -> safe_contacts (exact email match, missing name only)
    for th in cur.execute("SELECT client_email, contact_name FROM threads").fetchall():
        cname = (th["contact_name"] or "").strip()
        if not cname:
            continue
        for e in split_emails(th["client_email"]):
            for sid in sc_by_email.get(e, ()):
                sc = sc_by_id[sid]
                if not (sc["first_name"] or "").strip() and not (sc["last_name"] or "").strip():
                    parts = cname.split(None, 1)
                    fn, ln = parts[0], (parts[1] if len(parts) > 1 else "")
                    stats["sc_name_from_threads"] += 1
                    sc["first_name"], sc["last_name"] = fn, ln
                    if not dry_run:
                        cur.execute("UPDATE safe_contacts SET first_name=?, last_name=? WHERE id=?", (fn, ln, sid))

    return stats


def import_google_csv(conn: sqlite3.Connection, csv_path: Path, dry_run: bool = False) -> dict[str, int]:
    """Enrich existing safe_contacts missing name/phone from a Google Contacts CSV export."""
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    sc_rows = cur.execute("SELECT id, first_name, last_name, email, alt_emails, phone FROM safe_contacts").fetchall()
    sc_by_email: dict[str, list[dict]] = defaultdict(list)
    for r in sc_rows:
        d = dict(r)
        for e in set(split_emails(d["email"]) + split_emails(d["alt_emails"])):
            sc_by_email[e].append(d)

    stats = {"csv_rows": 0, "names_filled": 0, "phones_filled": 0}
    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            stats["csv_rows"] += 1
            fn = (row.get("First Name") or row.get("Given Name") or "").strip()
            ln = (row.get("Last Name") or row.get("Family Name") or "").strip()
            emails = []
            phones = []
            for k, v in row.items():
                if not v:
                    continue
                kl = k.lower()
                if "e-mail" in kl or "email" in kl:
                    emails.extend(split_emails(v))
                elif "phone" in kl:
                    phones.extend(split_phones(v))
            for e in set(emails):
                for sc in sc_by_email.get(e, ()):
                    if not (sc["first_name"] or "").strip() and not (sc["last_name"] or "").strip() and (fn or ln):
                        stats["names_filled"] += 1
                        sc["first_name"], sc["last_name"] = fn, ln
                        if not dry_run:
                            cur.execute("UPDATE safe_contacts SET first_name=?, last_name=? WHERE id=?", (fn, ln, sc["id"]))
                    if not (sc["phone"] or "").strip() and phones:
                        stats["phones_filled"] += 1
                        sc["phone"] = phones[0]
                        if not dry_run:
                            cur.execute("UPDATE safe_contacts SET phone=? WHERE id=?", (phones[0], sc["id"]))
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    ap.add_argument("--google-csv", type=Path, default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not args.dry_run:
        bak = backup_db(args.db)
        print(f"Backup created: {bak}")

    conn = sqlite3.connect(str(args.db), timeout=30.0)
    try:
        db_stats = run_db_backfill(conn, dry_run=args.dry_run)
        print(f"DB backfill ({'dry-run' if args.dry_run else 'applied'}): {db_stats}")
        if args.google_csv:
            g_stats = import_google_csv(conn, args.google_csv, dry_run=args.dry_run)
            print(f"Google CSV enrich ({'dry-run' if args.dry_run else 'applied'}): {g_stats}")
        if not args.dry_run:
            conn.commit()
        integ = conn.execute("PRAGMA integrity_check").fetchone()[0]
        print(f"integrity_check: {integ}")
        assert integ == "ok"
    finally:
        conn.close()


if __name__ == "__main__":
    main()
