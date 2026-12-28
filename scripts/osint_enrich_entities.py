"""Live website OSINT enricher for Mauritius entities missing email, phone, WhatsApp, or social links."""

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

DEFAULT_DB = Path(os.environ.get("MAU_DB_PATH") or r"C:\Users\deven\AppData\Local\aiDeven\mau.db")
BACKUP_DIR = Path(__file__).resolve().parent.parent / "backups"

_FREEMAIL = frozenset({
    "gmail.com", "yahoo.com", "yahoo.fr", "hotmail.com", "hotmail.fr",
    "outlook.com", "live.com", "icloud.com", "intnet.mu", "orange.mu", "myt.mu",
})
_BAD_EMAIL_SUBS = (
    "sentry", "wixpress", "example.", "wordpress", "cloudflare", "schema.org",
    "bootstrap", "noreply", "no-reply", "donotreply", "mailer-daemon", "postmaster",
    "yourdomain", "domain.com", "email.com", "test@", "user@", "name@", "info@example",
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".js", ".css", ".woff", ".pdf",
)
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,10}")
_MAILTO_RE = re.compile(r"mailto:([^\"'?\s>]+)", re.I)
_TEL_RE = re.compile(r"tel:([+\d\s\-()]{7,20})", re.I)
_MU_PHONE_RE = re.compile(r"(?:\+?230|00230|\(\s*230\s*\))\s*[-\s.]?\s*([24568]\d{2,3})\s*[-\s.]?\s*(\d{4})")
_MU_LABELED_PHONE_RE = re.compile(
    r"(?:tel|telephone|tél|phone|mob|mobile|whatsapp|call|hotline|fax)\s*[:.#]?\s*(?:\(?230\)?[-\s.]?)?([24568]\d{2,3})[-\s.]?(\d{4})",
    re.I,
)
_JSONLD_TEL_RE = re.compile(r'"telephone"\s*:\s*"([^"]{7,25})"', re.I)
_JSONLD_EMAIL_RE = re.compile(r'"email"\s*:\s*"([^"]+@[^"]+)"', re.I)
_CONTACT_HREF_RE = re.compile(r'href=["\']([^"\']*(?:contact|nous-contacter|a-propos|about)[^"\']*)["\']', re.I)
_WA_RE = re.compile(r"(?:wa\.me/|api\.whatsapp\.com/send\?(?:[^\"']*?&)?phone=)(\+?\d{7,15})", re.I)
_HREF_RE = re.compile(r'href=["\'](https?://[^"\']+)["\']', re.I)
_BAD_SOCIAL_SUBS = (
    "/sharer", "/share", "/intent/", "/plugins/", "/dialog/", "/tr?",
    "facebook.com/home", "twitter.com/home", "x.com/home", "linkedin.com/share",
    "wixsite", "wordpress", "squarespace", "shopify",
)


def extract_domains(raw: str | None) -> list[str]:
    if not raw:
        return []
    out: list[str] = []
    for part in re.split(r"[,;\s|\"'\[\]]+", str(raw).lower()):
        d = re.sub(r"^https?://", "", part).split("/")[0].replace("www.", "").strip()
        if d and "." in d and d not in _FREEMAIL and d not in out:
            out.append(d)
    return out


def parse_list(val: Any) -> list[str]:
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


def parse_social(val: Any) -> dict[str, str]:
    if not val:
        return {}
    txt = str(val).strip()
    if txt.startswith("{"):
        try:
            obj = json.loads(txt)
            if isinstance(obj, dict):
                return {str(k).lower(): str(v).strip() for k, v in obj.items() if str(v).strip()}
        except Exception:
            pass
    return {}


def norm_mu_phone(raw: str) -> str:
    d = re.sub(r"\D+", "", raw)
    if d.startswith("00230"):
        d = d[5:]
    elif d.startswith("230") and len(d) >= 10:
        d = d[3:]
    if len(d) == 8 and d[0] == "5":
        return f"+230 {d}"
    if len(d) == 7 and d[0] in "2468":
        return f"+230 {d}"
    return ""


def norm_intl_phone(raw: str) -> str:
    d = re.sub(r"\D+", "", raw)
    if d.startswith("00") and len(d) >= 10:
        d = d[2:]
    if 8 <= len(d) <= 15:
        mu = norm_mu_phone(d)
        return mu or f"+{d}"
    return ""


def extract_signals(body: str, domain: str, intl: bool = False) -> dict[str, Any]:
    text = html_lib.unescape(body)
    emails: list[str] = []
    for raw in _MAILTO_RE.findall(text) + _JSONLD_EMAIL_RE.findall(text) + _EMAIL_RE.findall(text):
        em = raw.strip().lower().strip(".,;:")
        if "@" not in em or len(em) > 90 or any(b in em for b in _BAD_EMAIL_SUBS):
            continue
        em_dom = em.split("@", 1)[1]
        if "." not in em_dom or em_dom.startswith("."):
            continue
        if em not in emails:
            emails.append(em)

    phones: list[str] = []
    for raw in _TEL_RE.findall(text) + _JSONLD_TEL_RE.findall(text):
        p = norm_intl_phone(raw) if intl else norm_mu_phone(raw)
        if p and p not in phones:
            phones.append(p)
    for m in _MU_PHONE_RE.finditer(text):
        p = norm_mu_phone(m.group(1) + m.group(2))
        if p and p not in phones:
            phones.append(p)
    if not intl:
        for m in _MU_LABELED_PHONE_RE.finditer(text):
            p = norm_mu_phone(m.group(1) + m.group(2))
            if p and p not in phones:
                phones.append(p)

    whatsapps: list[str] = []
    for raw in _WA_RE.findall(text):
        digits = re.sub(r"\D+", "", raw)
        if len(digits) >= 7:
            mu = norm_mu_phone(digits)
            val = mu or f"+{digits}"
            if val not in whatsapps:
                whatsapps.append(val)

    socials: dict[str, str] = {}
    for url in _HREF_RE.findall(text):
        low = url.lower().split("?")[0].rstrip("/")
        if any(b in low for b in _BAD_SOCIAL_SUBS):
            continue
        if "facebook.com/" in low and "facebook" not in socials and len(low) > 22:
            socials["facebook"] = url.split("?")[0].rstrip("/")
        elif "instagram.com/" in low and "instagram" not in socials and len(low) > 23:
            socials["instagram"] = url.split("?")[0].rstrip("/")
        elif ("linkedin.com/company/" in low or "linkedin.com/in/" in low) and "linkedin" not in socials:
            socials["linkedin"] = url.split("?")[0].rstrip("/")
        elif ("x.com/" in low or "twitter.com/" in low) and "x" not in socials and len(low) > 16:
            socials["x"] = url.split("?")[0].rstrip("/")

    # Prioritize emails on the entity's own domain stem
    stem = domain.split(".", 1)[0]
    emails.sort(key=lambda e: (0 if stem in e.split("@", 1)[1] else 1, e))
    return {"emails": emails[:8], "phones": phones[:6], "whatsapps": whatsapps[:3], "socials": socials}


def fetch_page(client: httpx.Client, url: str) -> str:
    try:
        r = client.get(url, follow_redirects=True)
        if r.status_code == 200 and "text/html" in r.headers.get("content-type", "").lower():
            return r.text[:250_000]
    except Exception:
        pass
    return ""


def scrape_entity(row: dict[str, Any], headers: dict[str, str], intl: bool = False, deep: bool = False) -> dict[str, Any] | None:
    doms = extract_domains(row["domains"])
    if not doms:
        return None
    dom = doms[0]
    found_emails: list[str] = []
    found_phones: list[str] = []
    found_wa: list[str] = []
    found_soc: dict[str, str] = {}

    need_em = not parse_list(row["emails"])
    need_ph = not parse_list(row["phones"])
    need_wa = not parse_list(row["whatsapp"])
    need_soc = not parse_social(row["social_links"])

    with httpx.Client(timeout=5.0, headers=headers, verify=False, max_redirects=5) as client:
        base = ""
        body = ""
        for cand in (f"https://{dom}", f"https://www.{dom}", f"http://{dom}"):
            body = fetch_page(client, cand)
            if body:
                base = cand
                break
        if not body:
            return None

        pages = [body]
        sig = extract_signals(body, dom, intl=intl)
        for e in sig["emails"]:
            if e not in found_emails: found_emails.append(e)
        for p in sig["phones"]:
            if p not in found_phones: found_phones.append(p)
        for w in sig["whatsapps"]:
            if w not in found_wa: found_wa.append(w)
        for k, v in sig["socials"].items():
            found_soc.setdefault(k, v)

        if (need_ph and not found_phones) or (need_em and not found_emails) or (deep and need_soc and not found_soc):
            cand_paths = ["/contact", "/contact-us", "/contactez-nous"]
            if deep:
                cand_paths.extend(["/en/contact", "/fr/contact", "/nous-contacter", "/about", "/about-us", "/a-propos"])
                # Discover contact links directly from homepage HTML
                for href in _CONTACT_HREF_RE.findall(body)[:4]:
                    h = href.strip()
                    if h.startswith("/") and not h.startswith("//") and h not in cand_paths:
                        cand_paths.insert(0, h)
            seen_u: set[str] = set()
            for path in cand_paths[:6 if deep else 3]:
                url = path if path.startswith("http") else (base + path)
                if url in seen_u:
                    continue
                seen_u.add(url)
                sub = fetch_page(client, url)
                if sub:
                    s2 = extract_signals(sub, dom, intl=intl)
                    for e in s2["emails"]:
                        if e not in found_emails: found_emails.append(e)
                    for p in s2["phones"]:
                        if p not in found_phones: found_phones.append(p)
                    for w in s2["whatsapps"]:
                        if w not in found_wa: found_wa.append(w)
                    for k, v in s2["socials"].items():
                        found_soc.setdefault(k, v)
                    if (not need_ph or found_phones) and (not need_em or found_emails):
                        break

    updates: dict[str, Any] = {}
    if found_emails and need_em:
        updates["emails"] = found_emails[:5]
    if found_phones and need_ph:
        updates["phones"] = found_phones[:4]
    if found_wa and need_wa:
        updates["whatsapp"] = found_wa[:2]
    if found_soc and need_soc:
        updates["socials"] = found_soc
    if not updates:
        return None
    return {"id": row["id"], "domain": dom, "updates": updates}


def backup_db(db_path: Path) -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    dst = BACKUP_DIR / f"mau_pre_live_osint_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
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
    ap.add_argument("--table", choices=("entities", "international_entities"), default="entities")
    ap.add_argument("--limit", type=int, default=0, help="0 = all targets")
    ap.add_argument("--workers", type=int, default=20)
    ap.add_argument("--deep", action="store_true", help="Check EN/FR/discovered contact links and JSON-LD/labeled MU phones")
    ap.add_argument("--missing-core", action="store_true", help="Target only rows missing email, phone, or social_links")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    is_intl = args.table == "international_entities"

    conn = sqlite3.connect(str(args.db), timeout=30.0)
    conn.row_factory = sqlite3.Row
    rows = [dict(r) for r in conn.execute(
        "SELECT id, legal_name, domains, emails, phones, whatsapp, social_links "
        f"FROM {args.table} WHERE TRIM(COALESCE(domains,'')) NOT IN ('','[]')"
    ).fetchall()]
    conn.close()

    targets = []
    for r in rows:
        if not extract_domains(r["domains"]):
            continue
        if args.missing_core:
            if not (parse_list(r["emails"]) and parse_list(r["phones"]) and parse_social(r["social_links"])):
                targets.append(r)
        elif not (parse_list(r["emails"]) and parse_list(r["phones"]) and parse_list(r["whatsapp"]) and parse_social(r["social_links"])):
            targets.append(r)

    targets.sort(key=lambda r: (0 if not parse_list(r["phones"]) else 1, 0 if not parse_list(r["emails"]) else 1))
    if args.limit > 0:
        targets = targets[: args.limit]
    print(f"Targets queued: {len(targets)} (workers={args.workers}, dry_run={args.dry_run})", flush=True)

    bak = None
    if not args.dry_run:
        bak = backup_db(args.db)
        print(f"Backup: {bak}", flush=True)

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.8,fr;q=0.6",
    }
    stats = {"scanned": 0, "enriched": 0, "added_email": 0, "added_phone": 0, "added_wa": 0, "added_social": 0}
    pending: list[dict[str, Any]] = []

    def flush(batch: list[dict[str, Any]]) -> None:
        if args.dry_run or not batch:
            return
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        c = sqlite3.connect(str(args.db), timeout=30.0)
        for item in batch:
            u = item["updates"]
            sets: list[str] = ["osint_enriched_at=?", "enrichment_source='live_website_osint'"]
            vals: list[Any] = [now]
            if "emails" in u:
                sets.append("emails=?")
                vals.append(", ".join(u["emails"]))
            if "phones" in u:
                sets.append("phones=?")
                vals.append(", ".join(u["phones"]))
            if "whatsapp" in u:
                sets.append("whatsapp=?")
                vals.append(", ".join(u["whatsapp"]))
            if "socials" in u:
                sets.append("social_links=?")
                vals.append(json.dumps(u["socials"]))
            vals.append(item["id"])
            c.execute(f"UPDATE {args.table} SET {', '.join(sets)} WHERE id=?", tuple(vals))
        c.commit()
        c.close()

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(scrape_entity, r, headers, is_intl, args.deep) for r in targets]
        for fut in as_completed(futs):
            stats["scanned"] += 1
            res = fut.result()
            if res:
                stats["enriched"] += 1
                u = res["updates"]
                if "emails" in u: stats["added_email"] += 1
                if "phones" in u: stats["added_phone"] += 1
                if "whatsapp" in u: stats["added_wa"] += 1
                if "socials" in u: stats["added_social"] += 1
                pending.append(res)
                if args.dry_run and stats["enriched"] <= 15:
                    print(f"  [SAMPLE] {res['domain']}: {u}", flush=True)
            if len(pending) >= 100:
                flush(pending)
                pending.clear()
            if stats["scanned"] % 250 == 0 or stats["scanned"] == len(targets):
                print(f"  Progress: {stats['scanned']}/{len(targets)} | enriched={stats['enriched']} (+em={stats['added_email']}, +ph={stats['added_phone']}, +wa={stats['added_wa']}, +soc={stats['added_social']})", flush=True)

    flush(pending)
    print(f"DONE: {stats}", flush=True)
    if not args.dry_run:
        c = sqlite3.connect(str(args.db), timeout=30.0)
        integ = c.execute("PRAGMA integrity_check").fetchone()[0]
        c.close()
        print(f"integrity_check: {integ}", flush=True)


if __name__ == "__main__":
    main()
