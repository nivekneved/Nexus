"""Web, DNS, and social discovery helpers for Skill: osint."""

from __future__ import annotations
import logging

from contextlib import closing
import html as _html
import json
from pathlib import Path
import re
import sqlite3
import ssl
from typing import Any
import urllib.parse
import urllib.request

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
MAU_DB = ROOT_DIR / "local_ai" / "mau.db"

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
    from nexus.core.utils import clean_domain as _shared_clean_domain
    return _shared_clean_domain(
        raw,
        strip_www=True,
        blocked_domains=_GENERIC_EMAIL_DOMAINS | _SOCIAL_OR_DIR_DOMAINS,
    )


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
    except Exception as _exc:
        logging.getLogger(__name__).debug("%s", _exc)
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
    except Exception as _exc:
        logging.getLogger(__name__).debug("%s", _exc)
    try:
        for txt in resolver.resolve(domain, "TXT"):
            if "v=spf1" in str(txt).lower():
                has_spf = True
                break
    except Exception as _exc:
        logging.getLogger(__name__).debug("%s", _exc)
    try:
        for txt in resolver.resolve(f"_dmarc.{domain}", "TXT"):
            if "v=dmarc1" in str(txt).lower():
                has_dmarc = True
                break
    except Exception as _exc:
        logging.getLogger(__name__).debug("%s", _exc)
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


def _probe_verified_handles(name: str, extra_handles: list[str] | None = None) -> dict[str, Any]:
    """Verify public developer/creator profiles directly via HTTP 200 / JSON APIs (zero guessing)."""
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
        if "github" not in found_socials:
            try:
                req = urllib.request.Request(f"https://api.github.com/users/{h}", headers={"User-Agent": "aiDeven-OSINT/2.0", "Accept": "application/vnd.github+json"})
                with urllib.request.urlopen(req, context=ctx, timeout=4) as r:
                    if r.status == 200:
                        data = json.loads(r.read(64_000).decode("utf-8", "ignore"))
                        gh_name = (data.get("name") or "").lower()
                        gh_loc = (data.get("location") or "").lower()
                        gh_bio = (data.get("bio") or "").lower()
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
            except Exception as _exc:
                logging.getLogger(__name__).debug("%s", _exc)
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


def _run_primary_web_discovery(
    primary_query: str,
    tokens: list[str],
    chosen_dom: str,
) -> tuple[dict[str, Any], list[str], list[str], str]:
    """Run primary live web search, filter relevant hits, and infer domain if missing."""
    primary_search = _live_web_search(primary_query, max_results=8)
    discovered_titles: list[str] = []
    blob_parts: list[str] = []
    for item in primary_search["results"]:
        hay = f"{item['title']} {item['url']} {item['snippet']}".lower()
        if tokens and not any(t in hay for t in tokens):
            continue
        discovered_titles.append(item["title"])
        blob_parts.append(f"{item['title']} {item['url']} {item['snippet']}")
        if not chosen_dom:
            cand = _clean_domain(item["url"])
            if cand and not any(bad in cand for bad in _SOCIAL_OR_DIR_DOMAINS):
                chosen_dom = cand
    return primary_search, discovered_titles, blob_parts, chosen_dom


def _run_handle_pivot_probe(
    name: str,
    chosen_dom: str,
    em: str,
    dns_info: dict[str, Any],
    fetched_urls: list[str],
    discovered_emails: list[str],
    discovered_phones: list[str],
    discovered_socials: dict[str, str],
) -> tuple[str, dict[str, Any]]:
    """Derive handles from discovered socials/emails, probe APIs, and crawl second-hop URLs."""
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
    return chosen_dom, dns_info


def _run_deep_social_searches(
    soc_anchor: str,
    tokens: list[str],
    chosen_dom: str,
    discovered_socials: dict[str, str],
    discovered_emails: list[str],
    discovered_phones: list[str],
    search_logs: list[dict[str, Any]],
) -> None:
    """Run targeted social platform searches and a second-pass handle pivot search."""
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
