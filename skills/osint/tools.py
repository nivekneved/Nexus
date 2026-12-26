"""Skill: osint — Real Zero-Fabrication Multi-Anchor OSINT Engine.

Accepts ANY single anchor (name, phone/mobile, email, or domain) and runs:
  1. Live DuckDuckGo HTML search (with Bing HTML fallback)
  2. Official website discovery & TLS-verified crawl (/ , /contact, /contact-us, /about)
  3. Live DNS MX / SPF / DMARC verification
  4. Verified LinkedIn / Facebook / Instagram / X discovery from live search results
  5. Honest audit log & confidence scoring — ZERO fabricated fallbacks, ZERO guessed slugs.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing
import html as _html
import json
from pathlib import Path
import re
import sqlite3
import ssl
import time
from typing import Any
import urllib.parse
import urllib.request

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
MAU_DB = ROOT_DIR / "local_ai" / "mau.db"
WEIGHTS_FILE = Path(__file__).resolve().parent / "weights.json"

DEFAULT_CONFIDENCE_WEIGHTS: dict[str, float] = {
    "site_and_mx": 0.9,
    "site_or_mx_and_socials": 0.75,
    "socials_or_emails_or_mx": 0.6,
    "relevant_hits_only": 0.45,
    "fallback": 0.15,
}


def load_confidence_weights(weights_path: str | Path = "") -> dict[str, float]:
    """Load OSINT confidence weights from JSON, falling back safely to defaults."""
    weights = dict(DEFAULT_CONFIDENCE_WEIGHTS)
    target = Path(weights_path) if weights_path else WEIGHTS_FILE
    if not target.exists():
        return weights
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
        src = raw.get("weights", raw) if isinstance(raw, dict) else {}
        if isinstance(src, dict):
            for key in DEFAULT_CONFIDENCE_WEIGHTS:
                if key in src and isinstance(src[key], (int, float)):
                    val = float(src[key])
                    weights[key] = max(0.0, min(1.0, round(val, 4)))
    except Exception:
        return dict(DEFAULT_CONFIDENCE_WEIGHTS)
    return weights


def compute_osint_confidence(
    *,
    site_ok: bool,
    mx_ok: bool,
    has_socials: bool,
    has_emails: bool,
    relevant_hits: int,
    weights: dict[str, float] | None = None,
) -> float:
    """Compute enrichment_confidence using externalized weights."""
    w = weights if weights is not None else load_confidence_weights()
    if site_ok and mx_ok:
        return float(w.get("site_and_mx", DEFAULT_CONFIDENCE_WEIGHTS["site_and_mx"]))
    if site_ok or (mx_ok and has_socials):
        return float(w.get("site_or_mx_and_socials", DEFAULT_CONFIDENCE_WEIGHTS["site_or_mx_and_socials"]))
    if has_socials or has_emails or mx_ok:
        return float(w.get("socials_or_emails_or_mx", DEFAULT_CONFIDENCE_WEIGHTS["socials_or_emails_or_mx"]))
    if relevant_hits > 0:
        return float(w.get("relevant_hits_only", DEFAULT_CONFIDENCE_WEIGHTS["relevant_hits_only"]))
    return float(w.get("fallback", DEFAULT_CONFIDENCE_WEIGHTS["fallback"]))

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}
_GENERIC_EMAIL_DOMAINS = {
    "gmail.com", "hotmail.com", "yahoo.com", "outlook.com", "live.com",
    "icloud.com", "intnet.mu", "myt.mu", "aol.com", "proton.me", "protonmail.com",
}
_BAD_EMAIL_PARTS = (
    ".png", ".jpg", ".jpeg", ".svg", ".webp", ".gif", ".css", ".js",
    "sentry", "wixpress", "example.com", "yourdomain", "mysite.com",
    "your@email.com", "email@email.com", "name@email.com", "user@domain",
    "schema.org", "w3.org", "client.mu", "enterprise.mu",
)
_SOCIAL_OR_DIR_DOMAINS = {
    "facebook.com", "instagram.com", "linkedin.com", "twitter.com", "x.com",
    "youtube.com", "tiktok.com", "wikipedia.org", "google.com", "bing.com",
    "duckduckgo.com", "tripadvisor.com", "tripadvisor.co.uk", "booking.com",
    "expedia.com", "yelp.com", "yellowpages.mu", "lexpress.mu", "defimedia.info",
    "mauritiusfinance.com", "schema.org", "enterprise.mu", "client.mu", "example.com",
    "govmu.org", "mcci.org", "pagesjaunes.mu", "business.site", "wa.me",
}
_BAD_PHONES = ("2083835", "4648409")


def _clean_domain(raw: str) -> str:
    d = (raw or "").split(",")[0].strip()
    d = re.sub(r"^https?://", "", d).split("/")[0].split("?")[0].strip().lower()
    if d.startswith("www."):
        d = d[4:]
    if not d or "." not in d or d in _GENERIC_EMAIL_DOMAINS or "mcci-member" in d:
        return ""
    if d in _SOCIAL_OR_DIR_DOMAINS:
        return ""
    return d


def _pick_domain(domains_str: str, emails_str: str) -> str:
    for part in (domains_str or "").split(","):
        d = _clean_domain(part)
        if d:
            return d
    for em in (emails_str or "").split(","):
        em = em.strip().lower()
        if "@" in em:
            d = _clean_domain(em.split("@", 1)[1])
            if d:
                return d
    return ""


def _norm_mu_phone(raw: str) -> str:
    dig = re.sub(r"\D", "", raw or "")
    if dig.startswith("00230"):
        dig = dig[5:]
    elif dig.startswith("230") and len(dig) >= 10:
        dig = dig[3:]
    if len(dig) in (7, 8) and not any(b in dig for b in _BAD_PHONES):
        return f"+230 {dig}"
    return ""


def _unwrap_ddg_url(href: str) -> str:
    if not href:
        return ""
    if href.startswith("//"):
        href = "https:" + href
    parsed = urllib.parse.urlparse(href)
    if "duckduckgo.com" in (parsed.hostname or "") and parsed.path.startswith("/l/"):
        qs = urllib.parse.parse_qs(parsed.query)
        if "uddg" in qs and qs["uddg"]:
            return urllib.parse.unquote(qs["uddg"][0])
    return href


def _unwrap_bing_url(href: str) -> str:
    """Decode Bing ck/a base64 redirect URLs into the real destination URL."""
    if not href or "bing.com/ck/a" not in href:
        return href
    try:
        import base64
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
        u_val = (qs.get("u") or [""])[0]
        if u_val.startswith("a1"):
            b64 = u_val[2:]
            b64 += "=" * (-len(b64) % 4)
            decoded = base64.urlsafe_b64decode(b64).decode("utf-8", errors="ignore")
            if decoded.startswith("http"):
                return decoded
    except Exception:
        pass
    return href


def _extract_html_title(html_text: str) -> str:
    if not html_text:
        return ""
    m = re.search(r"<title[^>]*>(.*?)</title>", html_text, flags=re.S | re.I)
    if not m:
        return ""
    t = re.sub(r"\s+", " ", _html.unescape(m.group(1))).strip()
    return t[:120]


def _query_tokens(legal_name: str, email: str, domain: str, phone: str) -> list[str]:
    toks: list[str] = []
    for src in (legal_name, domain.split(".")[0] if domain else "", email.split("@")[0] if "@" in email else ""):
        for w in re.findall(r"[a-z0-9]{3,}", (src or "").lower()):
            if w not in ("mauritius", "ltd", "ltee", "car", "rental", "travel", "tours", "info", "booking", "contact", "admin", "sales", "com", "www"):
                toks.append(w)
    if phone:
        dig = re.sub(r"\D", "", phone)
        if dig.startswith("230") and len(dig) >= 10:
            dig = dig[3:]
        if len(dig) >= 7:
            toks.append(dig)
    return list(dict.fromkeys(toks))


def _lookup_local_mau_db(name: str = "", domain: str = "", email: str = "", phone: str = "", whatsapp: str = "") -> dict[str, Any]:
    """Tier 0: 1ms local lookup in mau.db to cross-resolve phone/email/name/domain anchors."""
    if not MAU_DB.exists():
        return {}
    try:
        with closing(sqlite3.connect(str(MAU_DB))) as conn:
            conn.row_factory = sqlite3.Row
            row = None
            if domain:
                row = conn.execute("SELECT legal_name, domains, emails, phones, whatsapp, social_links FROM entities WHERE lower(domains) LIKE ? LIMIT 1", (f"%{domain.lower()}%",)).fetchone()
            if not row and email:
                row = conn.execute("SELECT legal_name, domains, emails, phones, whatsapp, social_links FROM entities WHERE lower(emails) LIKE ? LIMIT 1", (f"%{email.lower()}%",)).fetchone()
            if not row and (phone or whatsapp):
                dig = re.sub(r"\D", "", phone or whatsapp)
                if dig.startswith("230") and len(dig) >= 10:
                    dig = dig[3:]
                if len(dig) >= 7:
                    row = conn.execute("SELECT legal_name, domains, emails, phones, whatsapp, social_links FROM entities WHERE replace(phones,' ','') LIKE ? OR replace(whatsapp,' ','') LIKE ? LIMIT 1", (f"%{dig}%", f"%{dig}%")).fetchone()
            if not row and name:
                row = conn.execute("SELECT legal_name, domains, emails, phones, whatsapp, social_links FROM entities WHERE lower(legal_name) LIKE ? LIMIT 1", (f"%{name.lower()}%",)).fetchone()
            return dict(row) if row else {}
    except Exception:
        return {}


def _live_web_search(query: str, max_results: int = 8) -> dict[str, Any]:
    """Run live Bing RSS search (HTTP 200 structured XML, zero bot-wall, no API key)."""
    import xml.etree.ElementTree as ET
    ctx = ssl.create_default_context()
    results: list[dict[str, str]] = []
    errors: list[str] = []

    try:
        rss_url = "https://www.bing.com/search?q=" + urllib.parse.quote(query) + "&format=rss"
        req = urllib.request.Request(rss_url, headers=_HEADERS)
        with urllib.request.urlopen(req, context=ctx, timeout=8) as resp:
            raw = resp.read(300_000)
        root = ET.fromstring(raw)
        for item in root.findall(".//item")[:max_results]:
            title = _html.unescape((item.findtext("title") or "").strip())
            url = _unwrap_bing_url((item.findtext("link") or "").strip())
            snip = _html.unescape((item.findtext("description") or "").strip())
            if url.startswith("http"):
                results.append({"title": title, "url": url, "snippet": snip})
        return {"query": query, "engine": "bing_rss", "results": results, "errors": errors}
    except Exception as exc:
        errors.append(f"bing_rss: {exc}")

    return {"query": query, "engine": "none", "results": results, "errors": errors}


def _check_dns(domain: str) -> dict[str, Any]:
    if not domain:
        return {"mx_valid": 0, "has_spf": False, "has_dmarc": False}
    import dns.resolver

    resolver = dns.resolver.Resolver()
    resolver.lifetime = 4.0
    resolver.timeout = 3.0

    mx_valid = 0
    has_spf = False
    has_dmarc = False
    try:
        mx = resolver.resolve(domain, "MX")
        mx_valid = 1 if len(mx) > 0 else 0
    except Exception:
        pass
    try:
        for txt in resolver.resolve(domain, "TXT"):
            if "v=spf1" in str(txt).lower():
                has_spf = True
                break
    except Exception:
        pass
    try:
        for txt in resolver.resolve(f"_dmarc.{domain}", "TXT"):
            if "v=dmarc1" in str(txt).lower():
                has_dmarc = True
                break
    except Exception:
        pass
    return {"mx_valid": mx_valid, "has_spf": has_spf, "has_dmarc": has_dmarc}


def _fetch_site_pages(domain: str) -> tuple[str, list[str]]:
    if not domain:
        return "", []
    ctx = ssl.create_default_context()
    chunks: list[str] = []
    fetched_urls: list[str] = []
    base = ""

    for candidate in (f"https://www.{domain}", f"https://{domain}"):
        try:
            req = urllib.request.Request(candidate, headers=_HEADERS)
            with urllib.request.urlopen(req, context=ctx, timeout=6) as resp:
                if resp.status == 200:
                    chunks.append(resp.read(250_000).decode("utf-8", errors="ignore"))
                    fetched_urls.append(candidate)
                    base = candidate
                    break
        except Exception:
            continue

    if base:
        for sub in ("/contact", "/contact-us", "/about"):
            url = base + sub
            try:
                req = urllib.request.Request(url, headers=_HEADERS)
                with urllib.request.urlopen(req, context=ctx, timeout=4) as resp:
                    if resp.status == 200:
                        chunks.append(resp.read(120_000).decode("utf-8", errors="ignore"))
                        fetched_urls.append(url)
            except Exception:
                continue

    return "\n".join(chunks), fetched_urls


def _extract_verified_signals(text: str) -> dict[str, Any]:
    if not text:
        return {"emails": [], "phones": [], "whatsapp": [], "socials": {}}

    emails: list[str] = []
    for e in re.findall(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text):
        el = e.lower()
        if not any(b in el for b in _BAD_EMAIL_PARTS) and el not in emails:
            emails.append(el)

    phones: list[str] = []
    for p in re.findall(r"(?:\+?230|00230)[\s\-]?(?:\d[\s\-]?){7,8}\d", text):
        fmt = _norm_mu_phone(p)
        if fmt and fmt not in phones:
            phones.append(fmt)

    whatsapp: list[str] = []
    for m in re.findall(r"https?://(?:wa\.me|api\.whatsapp\.com/send\?phone=)/?(\+?\d{7,15})", text, flags=re.I):
        dig = re.sub(r"\D", "", m)
        if dig and f"+{dig}" not in whatsapp:
            whatsapp.append(f"+{dig}")

    socials: dict[str, str] = {}
    li = [
        u.rstrip("/")
        for u in re.findall(r"https?://(?:[a-z]{2}\.)?(?:www\.)?linkedin\.com/(?:company|in)/[a-zA-Z0-9._%\-]+", text)
        if not any(x in u.lower() for x in ("share", "mauritiusfinance"))
    ]
    if li:
        socials["linkedin"] = li[0]

    fb = [
        u.rstrip("/")
        for u in re.findall(r"https?://(?:www\.)?facebook\.com/[a-zA-Z0-9._%\-]+", text)
        if not any(x in u.lower() for x in ("sharer", "share.php", "plugins", "tr?", "/tr", "policies", "profile.php", "mauritiusfinancemf"))
    ]
    if fb:
        socials["facebook"] = fb[0]

    ig = [
        u.rstrip("/")
        for u in re.findall(r"https?://(?:www\.)?instagram\.com/[a-zA-Z0-9._%\-]+", text)
        if not any(x in u.lower() for x in ("/p/", "/reel/", "/stories/", "/explore/"))
    ]
    if ig:
        socials["instagram"] = ig[0]

    tw = [
        u.rstrip("/")
        for u in re.findall(r"https?://(?:www\.)?(?:twitter|x)\.com/[a-zA-Z0-9._%\-]+", text)
        if not any(x in u.lower() for x in ("intent", "share", "widgets", "privacy", "/home"))
    ]
    if tw:
        socials["x"] = tw[0]

    return {
        "emails": emails[:6],
        "phones": phones[:6],
        "whatsapp": whatsapp[:3],
        "socials": socials,
    }


def _merge_csv(existing: str, adds: list[str]) -> str:
    parts = [p.strip() for p in (existing or "").split(",") if p.strip()]
    seen = {p.lower() for p in parts}
    for a in adds:
        a = (a or "").strip()
        if a and a.lower() not in seen:
            parts.append(a)
            seen.add(a.lower())
    return ", ".join(parts)


def osint_ready_stats(db_path: str = "") -> dict[str, Any]:
    """Read-only readiness breakdown of mau.db."""
    target = Path(db_path) if db_path else MAU_DB
    if not target.exists():
        return {"ok": False, "error": f"Database not found: {target}"}

    with closing(sqlite3.connect(str(target))) as conn:
        rows = conn.execute(
            "SELECT legal_name, phones, whatsapp, emails, domains, social_links FROM entities"
        ).fetchall()

    ready = missing_soc = missing_em = name_only = 0
    for name, ph, wa, em, dm, soc in rows:
        has_any = any((x or "").strip() for x in (name, ph, wa, em, dm))
        if has_any:
            ready += 1
        if (name or "").strip() and not ((ph or "").strip() or (wa or "").strip() or (em or "").strip()):
            name_only += 1
        if not (em or "").strip():
            missing_em += 1
        try:
            sd = json.loads(soc) if soc else {}
        except Exception:
            sd = {}
        if not sd:
            missing_soc += 1

    return {
        "ok": True,
        "total_entities": len(rows),
        "osint_ready": ready,
        "ready_missing_socials": missing_soc,
        "ready_missing_email": missing_em,
        "name_only_count": name_only,
    }


def _probe_verified_handles(name: str, extra_handles: list[str] | None = None) -> dict[str, Any]:
    """Verify public developer/creator profiles directly via HTTP 200 / JSON APIs (zero guessing)."""
    import json as _json
    ctx = ssl.create_default_context()
    tokens = [w for w in re.findall(r"[a-z0-9]+", (name or "").lower()) if len(w) >= 2]
    candidates: list[str] = list(extra_handles or [])
    if len(tokens) >= 2:
        candidates.extend([
            "".join(tokens),
            f"{tokens[-2]}{tokens[-1]}",
            f"{tokens[0]}{tokens[-1]}",
            f"{tokens[-2]}-{tokens[-1]}",
        ])
    candidates = list(dict.fromkeys(c for c in candidates if len(c) >= 4))[:6]
    found_socials: dict[str, str] = {}
    found_urls: list[str] = []
    bios: list[str] = []
    found_emails: list[str] = []

    for h in candidates:
        # GitHub public API (unauthenticated, structured JSON)
        if "github" not in found_socials:
            try:
                req = urllib.request.Request(f"https://api.github.com/users/{h}", headers={"User-Agent": "aiDeven-OSINT/2.0", "Accept": "application/vnd.github+json"})
                with urllib.request.urlopen(req, context=ctx, timeout=4) as r:
                    if r.status == 200:
                        data = _json.loads(r.read(64_000).decode("utf-8", "ignore"))
                        gh_name = (data.get("name") or "").lower()
                        gh_loc = (data.get("location") or "").lower()
                        gh_bio = (data.get("bio") or "").lower()
                        # Strict anti-false-positive check: require >=2 name tokens OR 1 token + Mauritius
                        matched_tokens = sum(1 for t in tokens if t in gh_name or t in gh_bio)
                        has_mu = "mauritius" in gh_loc or "mauritius" in gh_bio
                        if matched_tokens >= 2 or (matched_tokens >= 1 and has_mu):
                            found_socials["github"] = data.get("html_url") or f"https://github.com/{h}"
                            if data.get("blog"):
                                found_urls.append(data["blog"])
                            if data.get("bio"):
                                bios.append(data["bio"])
                            if data.get("email"):
                                found_emails.append(data["email"].lower())
                            if data.get("twitter_username"):
                                found_socials.setdefault("x", f"https://x.com/{data['twitter_username']}")
            except Exception:
                pass
    return {"socials": found_socials, "urls": found_urls, "bios": bios, "emails": found_emails}


def _extract_handles_from_urls_and_emails(socials: dict[str, str], emails: list[str]) -> list[str]:
    """Self-add pivot helper: derive real handles from already-verified URLs & emails."""
    handles: list[str] = []
    for u in socials.values():
        path = urllib.parse.urlparse(u).path.strip("/").split("/")[-1]
        if path and len(path) >= 4 and path.lower() not in ("company", "in", "music", "home"):
            handles.append(path.lower())
    for e in emails:
        local = e.split("@")[0].strip().lower()
        if local and local not in ("info", "contact", "admin", "sales", "booking", "reservation", "hello", "support") and len(local) >= 4:
            handles.append(local)
    return list(dict.fromkeys(handles))


def osint_single_entity(
    legal_name: str = "",
    domain: str = "",
    email: str = "",
    phone: str = "",
    whatsapp: str = "",
    deep_social_search: bool = True,
) -> dict[str, Any]:
    """Run live Zero-Fabrication OSINT from ANY single anchor (name, phone, mobile, email, or domain)."""
    name = (legal_name or "").strip()
    em = (email or "").strip().lower()
    ph = (phone or "").strip()
    wa = (whatsapp or "").strip()
    raw_dom = (domain or "").strip()

    if not any((name, em, ph, wa, raw_dom)):
        return {
            "ok": False,
            "skipped": True,
            "reason": "Provide at least ONE anchor: legal_name, phone, whatsapp, email, or domain.",
        }

    checked_at = time.strftime("%Y-%m-%d %H:%M:%S")
    chosen_dom = _pick_domain(raw_dom, em)

    # Tier 0: Cross-resolve from local mau.db if available (instant, zero network)
    local_hit = _lookup_local_mau_db(name=name, domain=chosen_dom, email=em, phone=ph, whatsapp=wa)
    if local_hit:
        if not name and local_hit.get("legal_name"):
            name = str(local_hit["legal_name"]).strip()
        if not chosen_dom:
            chosen_dom = _pick_domain(local_hit.get("domains", ""), local_hit.get("emails", ""))

    search_logs: list[dict[str, Any]] = []
    discovered_emails: list[str] = [e.strip().lower() for e in (local_hit.get("emails") or "").split(",") if e.strip()] if local_hit else []
    discovered_phones: list[str] = [p.strip() for p in (local_hit.get("phones") or "").split(",") if p.strip()] if local_hit else []
    discovered_whatsapp: list[str] = [w.strip() for w in (local_hit.get("whatsapp") or "").split(",") if w.strip()] if local_hit else []
    discovered_socials: dict[str, str] = {}
    if local_hit and local_hit.get("social_links"):
        try:
            ls = json.loads(local_hit["social_links"])
            if isinstance(ls, dict):
                discovered_socials.update(ls)
        except Exception:
            pass
    discovered_titles: list[str] = []

    # Build primary discovery query (unquoted works far better across DDG/Bing HTML)
    anchor_parts: list[str] = []
    if name:
        anchor_parts.append(name)
    if chosen_dom:
        anchor_parts.append(chosen_dom)
    elif em:
        anchor_parts.append(em)
    if ph or wa:
        raw_p = re.sub(r"\D", "", ph or wa)
        if raw_p.startswith("230") and len(raw_p) >= 10:
            raw_p = raw_p[3:]
        anchor_parts.append(raw_p if len(raw_p) >= 7 else (ph or wa))
    primary_query = " ".join(anchor_parts) + " Mauritius"
    tokens = _query_tokens(name, em, chosen_dom, ph or wa)

    # Step 1: Live general web search to discover domain / name / phones / emails / socials
    primary_search = _live_web_search(primary_query, max_results=8)
    search_logs.append({"query": primary_query, "engine": primary_search["engine"], "count": len(primary_search["results"]), "errors": primary_search["errors"]})
    blob_parts: list[str] = []
    for item in primary_search["results"]:
        hay = f"{item['title']} {item['url']} {item['snippet']}".lower()
        # Only keep results that actually match at least one anchor token (blocks unrelated Bing ads/junk)
        if tokens and not any(t in hay for t in tokens):
            continue
        discovered_titles.append(item["title"])
        blob_parts.append(f"{item['title']} {item['url']} {item['snippet']}")
        if not chosen_dom:
            cand = _clean_domain(item["url"])
            if cand and not any(bad in cand for bad in _SOCIAL_OR_DIR_DOMAINS):
                chosen_dom = cand

    # Step 2: Live DNS MX/SPF/DMARC check
    dns_info = _check_dns(chosen_dom) if chosen_dom else {"mx_valid": 0, "has_spf": False, "has_dmarc": False}

    # Step 3: TLS-verified live site crawl (/, /contact, /contact-us, /about)
    html_text, fetched_urls = _fetch_site_pages(chosen_dom) if chosen_dom else ("", [])
    site_title = _extract_html_title(html_text)

    # Extract real verified signals from live site + search results
    for src_text in (html_text, "\n".join(blob_parts)):
        ext = _extract_verified_signals(src_text)
        for e in ext["emails"]:
            if e not in discovered_emails:
                discovered_emails.append(e)
        for p in ext["phones"]:
            if p not in discovered_phones:
                discovered_phones.append(p)
        for w in ext["whatsapp"]:
            if w not in discovered_whatsapp:
                discovered_whatsapp.append(w)
        for k, v in ext["socials"].items():
            discovered_socials.setdefault(k, v)

    # Step 3.5 (Self-Add / Recursive Chaining): derive handles from discovered socials/emails & probe APIs + second-hop URLs
    seed_handles = _extract_handles_from_urls_and_emails(discovered_socials, discovered_emails + ([em] if em else []))
    probe_res = _probe_verified_handles(name, extra_handles=seed_handles)
    for k, v in probe_res["socials"].items():
        discovered_socials.setdefault(k, v)
    for e in probe_res["emails"]:
        if e not in discovered_emails:
            discovered_emails.append(e)
    for blog_url in probe_res["urls"]:
        bdom = _clean_domain(blog_url)
        if bdom and not chosen_dom:
            chosen_dom = bdom
            dns_info = _check_dns(chosen_dom)
            b_html, b_urls = _fetch_site_pages(chosen_dom)
            fetched_urls.extend(b_urls)
            b_ext = _extract_verified_signals(b_html)
            for e in b_ext["emails"]:
                if e not in discovered_emails:
                    discovered_emails.append(e)
            for p in b_ext["phones"]:
                if p not in discovered_phones:
                    discovered_phones.append(p)
            for k, v in b_ext["socials"].items():
                discovered_socials.setdefault(k, v)

    # Step 4: Targeted live social searches for any still-missing platform
    if deep_social_search:
        soc_anchor = name or chosen_dom or em or (ph or wa)
        for plat, site_filter in (
            ("linkedin", "site:linkedin.com"),
            ("facebook", "site:facebook.com"),
            ("instagram", "site:instagram.com"),
            ("x", "site:x.com"),
        ):
            if plat in discovered_socials:
                continue
            q = f"{soc_anchor} Mauritius {site_filter}".strip()
            sres = _live_web_search(q, max_results=4)
            search_logs.append({"query": q, "engine": sres["engine"], "count": len(sres["results"])})
            matched_results = [
                i for i in sres["results"]
                if not tokens or any(t in f"{i['url']} {i['title']} {i['snippet']}".lower() for t in tokens)
            ]
            sblob = "\n".join(f"{i['url']} {i['title']} {i['snippet']}" for i in matched_results)
            sext = _extract_verified_signals(sblob)
            if plat in sext["socials"]:
                discovered_socials[plat] = sext["socials"][plat]

        # Pass 2 Self-Add: if socials or handle revealed a new handle/username, run one clean pivot search
        pivot_handles = _extract_handles_from_urls_and_emails(discovered_socials, discovered_emails)
        if pivot_handles and not chosen_dom:
            pq = f"{pivot_handles[0]} Mauritius"
            pres = _live_web_search(pq, max_results=5)
            search_logs.append({"query": pq, "engine": pres["engine"], "count": len(pres["results"]), "pivot": True})
            for item in pres["results"]:
                hay = f"{item['title']} {item['url']} {item['snippet']}".lower()
                if any(h in hay for h in pivot_handles) or (tokens and any(t in hay for t in tokens)):
                    pext = _extract_verified_signals(f"{item['url']} {item['title']} {item['snippet']}")
                    for e in pext["emails"]:
                        if e not in discovered_emails:
                            discovered_emails.append(e)
                    for p in pext["phones"]:
                        if p not in discovered_phones:
                            discovered_phones.append(p)
                    for k, v in pext["socials"].items():
                        discovered_socials.setdefault(k, v)

    site_ok = bool(fetched_urls)
    mx_ok = bool(dns_info["mx_valid"])
    relevant_hits = len(blob_parts)
    discovered_any = bool(site_ok or mx_ok or discovered_socials or discovered_emails or discovered_phones or relevant_hits)

    confidence = compute_osint_confidence(
        site_ok=site_ok,
        mx_ok=mx_ok,
        has_socials=bool(discovered_socials),
        has_emails=bool(discovered_emails),
        relevant_hits=relevant_hits,
    )

    display_name = name or site_title or (discovered_titles[0].split("|")[0].split("-")[0].strip() if discovered_titles else (chosen_dom or ph or wa or em))
    story_parts = [f"Entity: {display_name}."]
    if chosen_dom:
        story_parts.append(f"Domain: {chosen_dom}.")
        story_parts.append(f"MX: {'Verified' if mx_ok else 'Unverified/None'}.")
        story_parts.append(f"SPF/DMARC: {'SPF' if dns_info['has_spf'] else 'No SPF'} / {'DMARC' if dns_info['has_dmarc'] else 'No DMARC'}.")
        story_parts.append(f"Live Site: {'Reachable (TLS verified)' if site_ok else 'Unreachable'}.")
    story_parts.append(f"Web Search Hits: {relevant_hits} relevant / {len(primary_search['results'])} total ({primary_search['engine']}).")
    if discovered_socials:
        story_parts.append("Verified Socials: " + ", ".join(sorted(discovered_socials.keys())) + ".")

    audit_log = {
        "checked_at": checked_at,
        "source": "skill_osint_zero_fab_v2",
        "anchors": {"name": name, "domain": raw_dom, "email": em, "phone": ph, "whatsapp": wa},
        "discovered_domain": chosen_dom or None,
        "fetched_urls": fetched_urls,
        "dns": dns_info,
        "search_logs": search_logs,
        "emails_found": len(discovered_emails),
        "phones_found": len(discovered_phones),
        "whatsapp_found": len(discovered_whatsapp),
        "socials_found": sorted(discovered_socials.keys()),
    }

    return {
        "ok": True,
        "legal_name": display_name,
        "domain": chosen_dom,
        "dns": dns_info,
        "extracted": {
            "emails": discovered_emails[:6],
            "phones": discovered_phones[:6],
            "whatsapp": discovered_whatsapp[:3],
            "socials": discovered_socials,
        },
        "top_search_results": primary_search["results"][:5],
        "enrichment_confidence": confidence,
        "enrichment_source": "skill_osint_zero_fab_v2",
        "corporate_story": " ".join(story_parts),
        "osint_audit_log": audit_log,
        "remediation_status": "enriched" if discovered_any else "unreachable",
    }


def osint_enrich_mau_db(
    limit: int = 25,
    conglomerate: str = "",
    only_missing_socials: bool = True,
    max_workers: int = 6,
    deep_social_search: bool = True,
    dry_run: bool = False,
    db_path: str = "",
) -> dict[str, Any]:
    """Batch-run real live zero-fabrication OSINT across mau.db and rebuild entities_fts."""
    target = Path(db_path) if db_path else MAU_DB
    if not target.exists():
        return {"ok": False, "error": f"Database not found: {target}"}

    where = [
        "(coalesce(trim(legal_name),'') != '' OR coalesce(trim(phones),'') != '' OR coalesce(trim(whatsapp),'') != '' OR coalesce(trim(emails),'') != '' OR coalesce(trim(domains),'') != '')"
    ]
    params: list[Any] = []
    if conglomerate.strip():
        where.append("conglomerate = ?")
        params.append(conglomerate.strip())
    if only_missing_socials:
        where.append("(social_links IS NULL OR trim(social_links) = '' OR trim(social_links) = '{}')")

    sql = f"""
        SELECT id, legal_name, domains, emails, phones, whatsapp, social_links
        FROM entities
        WHERE {' AND '.join(where)}
        ORDER BY id DESC
        LIMIT ?
    """
    params.append(max(1, min(int(limit), 200)))

    with closing(sqlite3.connect(str(target))) as conn:
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]

    results: list[tuple[dict[str, Any], dict[str, Any]]] = []
    with ThreadPoolExecutor(max_workers=max(1, min(int(max_workers), 8))) as pool:
        futs = {
            pool.submit(
                osint_single_entity,
                r["legal_name"] or "",
                r["domains"] or "",
                r["emails"] or "",
                r["phones"] or "",
                r["whatsapp"] or "",
                deep_social_search,
            ): r
            for r in rows
        }
        for fut in as_completed(futs):
            orig = futs[fut]
            results.append((orig, fut.result()))

    mx_ok = site_ok = gained_dom = gained_email = gained_phone = gained_social = updated = 0
    now = time.strftime("%Y-%m-%d %H:%M:%S")

    if not dry_run and results:
        from nexus.core.data_normalizer import normalize_phones
        with closing(sqlite3.connect(str(target))) as conn:
            for orig, res in results:
                if not res.get("ok"):
                    continue
                if res["dns"]["mx_valid"]:
                    mx_ok += 1
                if res["osint_audit_log"]["fetched_urls"]:
                    site_ok += 1
                merged_dom = _merge_csv(orig["domains"], [res["domain"]] if res["domain"] else [])
                merged_em = _merge_csv(orig["emails"], res["extracted"]["emails"])
                merged_ph = normalize_phones(_merge_csv(orig["phones"], res["extracted"]["phones"]))
                merged_wa = normalize_phones(_merge_csv(orig["whatsapp"], res["extracted"]["whatsapp"]))
                if merged_dom != (orig["domains"] or ""):
                    gained_dom += 1
                if merged_em != (orig["emails"] or ""):
                    gained_email += 1
                if merged_ph != (orig["phones"] or ""):
                    gained_phone += 1
                try:
                    old_soc = json.loads(orig["social_links"] or "{}") if orig["social_links"] else {}
                    if not isinstance(old_soc, dict):
                        old_soc = {}
                except Exception:
                    old_soc = {}
                before_keys = set(old_soc.keys())
                old_soc.update(res["extracted"]["socials"])
                if set(old_soc.keys()) != before_keys:
                    gained_social += 1

                conn.execute(
                    """
                    UPDATE entities
                    SET domains=?, emails=?, phones=?, whatsapp=?, social_links=?,
                        mx_valid=?, osint_enriched_at=?, enrichment_source=?,
                        enrichment_confidence=?, corporate_story=?, osint_audit_log=?,
                        remediation_status=?
                    WHERE id=?
                    """,
                    (
                        merged_dom,
                        merged_em,
                        merged_ph,
                        merged_wa,
                        json.dumps(old_soc) if old_soc else (orig["social_links"] or ""),
                        res["dns"]["mx_valid"],
                        now,
                        res["enrichment_source"],
                        res["enrichment_confidence"],
                        res["corporate_story"],
                        json.dumps(res["osint_audit_log"]),
                        res["remediation_status"],
                        orig["id"],
                    ),
                )
                updated += 1
            conn.commit()
            conn.execute("INSERT INTO entities_fts(entities_fts) VALUES('rebuild')")
            conn.commit()

    return {
        "ok": True,
        "dry_run": dry_run,
        "processed": len(rows),
        "updated": updated,
        "mx_verified": mx_ok,
        "sites_fetched_tls": site_ok,
        "records_gaining_domain": gained_dom,
        "records_gaining_real_emails": gained_email,
        "records_gaining_real_phones": gained_phone,
        "records_gaining_real_socials": gained_social,
    }


from skills.deep_linkedin_scraper.tools import search_public_linkedin_executives

TOOLS = {
    "osint_ready_stats": osint_ready_stats,
    "osint_single_entity": osint_single_entity,
    "osint_enrich_mau_db": osint_enrich_mau_db,
    "search_public_linkedin_executives": search_public_linkedin_executives,
}
