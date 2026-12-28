"""Skill: osint — Real Zero-Fabrication Multi-Anchor OSINT Engine.

Accepts ANY single anchor (name, phone/mobile, email, or domain) and runs:
  1. Live DuckDuckGo HTML search (with Bing HTML fallback)
  2. Official website discovery & TLS-verified crawl (/ , /contact, /contact-us, /about)
  3. Live DNS MX / SPF / DMARC verification
  4. Verified LinkedIn / Facebook / Instagram / X discovery from live search results
  5. Honest audit log & confidence scoring — ZERO fabricated fallbacks, ZERO guessed slugs.
"""

from __future__ import annotations
import logging

from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
import time
from typing import Any

from skills.deep_linkedin_scraper.tools import search_public_linkedin_executives
from skills.osint.discovery import (
    MAU_DB,
    ROOT_DIR,
    _BAD_EMAIL_PARTS,
    _BAD_PHONES,
    _GENERIC_EMAIL_DOMAINS,
    _HEADERS,
    _SOCIAL_OR_DIR_DOMAINS,
    _check_dns,
    _clean_domain,
    _extract_handles_from_urls_and_emails,
    _extract_html_title,
    _extract_verified_signals,
    _fetch_site_pages,
    _live_web_search,
    _lookup_local_mau_db,
    _norm_mu_phone,
    _pick_domain,
    _probe_verified_handles,
    _query_tokens,
    _run_deep_social_searches,
    _run_handle_pivot_probe,
    _run_primary_web_discovery,
    _unwrap_bing_url,
    _unwrap_ddg_url,
)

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


def _resolve_entity_anchors(
    legal_name: str,
    domain: str,
    email: str,
    phone: str,
    whatsapp: str,
) -> dict[str, Any]:
    """Normalize input anchors and cross-resolve initial signals from local mau.db."""
    name = (legal_name or "").strip()
    em = (email or "").strip().lower()
    ph = (phone or "").strip()
    wa = (whatsapp or "").strip()
    raw_dom = (domain or "").strip()
    chosen_dom = _pick_domain(raw_dom, em)

    local_hit = _lookup_local_mau_db(name=name, domain=chosen_dom, email=em, phone=ph, whatsapp=wa)
    if local_hit:
        if not name and local_hit.get("legal_name"):
            name = str(local_hit["legal_name"]).strip()
        if not chosen_dom:
            chosen_dom = _pick_domain(local_hit.get("domains", ""), local_hit.get("emails", ""))

    discovered_emails: list[str] = [e.strip().lower() for e in (local_hit.get("emails") or "").split(",") if e.strip()] if local_hit else []
    discovered_phones: list[str] = [p.strip() for p in (local_hit.get("phones") or "").split(",") if p.strip()] if local_hit else []
    discovered_whatsapp: list[str] = [w.strip() for w in (local_hit.get("whatsapp") or "").split(",") if w.strip()] if local_hit else []
    discovered_socials: dict[str, str] = {}
    if local_hit and local_hit.get("social_links"):
        try:
            ls = json.loads(local_hit["social_links"])
            if isinstance(ls, dict):
                discovered_socials.update(ls)
        except Exception as _exc:
            logging.getLogger(__name__).debug("%s", _exc)

    return {
        "name": name,
        "em": em,
        "ph": ph,
        "wa": wa,
        "raw_dom": raw_dom,
        "chosen_dom": chosen_dom,
        "discovered_emails": discovered_emails,
        "discovered_phones": discovered_phones,
        "discovered_whatsapp": discovered_whatsapp,
        "discovered_socials": discovered_socials,
    }


def _build_primary_osint_query(name: str, em: str, chosen_dom: str, ph: str, wa: str) -> tuple[str, list[str]]:
    """Build the primary unquoted web discovery query and matching anchor tokens."""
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
    return primary_query, tokens


def _merge_extracted_signals(
    src_text: str,
    discovered_emails: list[str],
    discovered_phones: list[str],
    discovered_whatsapp: list[str],
    discovered_socials: dict[str, str],
) -> None:
    """Extract verified signals from text and merge them into discovery collections."""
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


def _build_osint_story_and_audit(
    display_name: str,
    chosen_dom: str,
    dns_info: dict[str, Any],
    site_ok: bool,
    mx_ok: bool,
    relevant_hits: int,
    primary_search: dict[str, Any],
    discovered_socials: dict[str, str],
    checked_at: str,
    anchors: dict[str, str],
    fetched_urls: list[str],
    search_logs: list[dict[str, Any]],
    discovered_emails: list[str],
    discovered_phones: list[str],
    discovered_whatsapp: list[str],
) -> tuple[str, dict[str, Any]]:
    """Format the corporate story summary and structured OSINT audit log."""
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
        "anchors": anchors,
        "discovered_domain": chosen_dom or None,
        "fetched_urls": fetched_urls,
        "dns": dns_info,
        "search_logs": search_logs,
        "emails_found": len(discovered_emails),
        "phones_found": len(discovered_phones),
        "whatsapp_found": len(discovered_whatsapp),
        "socials_found": sorted(discovered_socials.keys()),
    }
    return " ".join(story_parts), audit_log


def osint_single_entity(
    legal_name: str = "",
    domain: str = "",
    email: str = "",
    phone: str = "",
    whatsapp: str = "",
    deep_social_search: bool = True,
) -> dict[str, Any]:
    """Run live Zero-Fabrication OSINT from ANY single anchor (name, phone, mobile, email, or domain)."""
    if not any(((legal_name or "").strip(), (email or "").strip(), (phone or "").strip(), (whatsapp or "").strip(), (domain or "").strip())):
        return {
            "ok": False,
            "skipped": True,
            "reason": "Provide at least ONE anchor: legal_name, phone, whatsapp, email, or domain.",
        }

    checked_at = time.strftime("%Y-%m-%d %H:%M:%S")
    ctx = _resolve_entity_anchors(legal_name, domain, email, phone, whatsapp)
    name, em, ph, wa, raw_dom, chosen_dom = ctx["name"], ctx["em"], ctx["ph"], ctx["wa"], ctx["raw_dom"], ctx["chosen_dom"]
    discovered_emails = ctx["discovered_emails"]
    discovered_phones = ctx["discovered_phones"]
    discovered_whatsapp = ctx["discovered_whatsapp"]
    discovered_socials = ctx["discovered_socials"]

    primary_query, tokens = _build_primary_osint_query(name, em, chosen_dom, ph, wa)
    primary_search, discovered_titles, blob_parts, chosen_dom = _run_primary_web_discovery(primary_query, tokens, chosen_dom)
    search_logs: list[dict[str, Any]] = [
        {"query": primary_query, "engine": primary_search["engine"], "count": len(primary_search["results"]), "errors": primary_search["errors"]}
    ]

    dns_info = _check_dns(chosen_dom) if chosen_dom else {"mx_valid": 0, "has_spf": False, "has_dmarc": False}
    html_text, fetched_urls = _fetch_site_pages(chosen_dom) if chosen_dom else ("", [])
    site_title = _extract_html_title(html_text)

    for src_text in (html_text, "\n".join(blob_parts)):
        _merge_extracted_signals(src_text, discovered_emails, discovered_phones, discovered_whatsapp, discovered_socials)

    chosen_dom, dns_info = _run_handle_pivot_probe(
        name, chosen_dom, em, dns_info, fetched_urls, discovered_emails, discovered_phones, discovered_socials
    )

    if deep_social_search:
        soc_anchor = name or chosen_dom or em or (ph or wa)
        _run_deep_social_searches(
            soc_anchor, tokens, chosen_dom, discovered_socials, discovered_emails, discovered_phones, search_logs
        )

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
    corporate_story, audit_log = _build_osint_story_and_audit(
        display_name, chosen_dom, dns_info, site_ok, mx_ok, relevant_hits, primary_search,
        discovered_socials, checked_at, {"name": name, "domain": raw_dom, "email": em, "phone": ph, "whatsapp": wa},
        fetched_urls, search_logs, discovered_emails, discovered_phones, discovered_whatsapp,
    )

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
        "corporate_story": corporate_story,
        "osint_audit_log": audit_log,
        "remediation_status": "enriched" if discovered_any else "unreachable",
    }


def _query_osint_candidates(
    target: Path,
    limit: int,
    conglomerate: str,
    only_missing_socials: bool,
) -> list[dict[str, Any]]:
    """Fetch candidate entity rows from mau.db matching OSINT enrichment filters."""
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
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def _run_osint_batch(
    rows: list[dict[str, Any]],
    max_workers: int,
    deep_social_search: bool,
) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """Execute osint_single_entity concurrently across candidate rows."""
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
            results.append((futs[fut], fut.result()))
    return results


def _persist_osint_batch(
    target: Path,
    results: list[tuple[dict[str, Any], dict[str, Any]]],
    now: str,
) -> dict[str, int]:
    """Persist OSINT enrichment results to mau.db and rebuild entities_fts."""
    from nexus.core.data_normalizer import normalize_phones

    counts = {"updated": 0, "mx_ok": 0, "site_ok": 0, "gained_dom": 0, "gained_email": 0, "gained_phone": 0, "gained_social": 0}
    with closing(sqlite3.connect(str(target))) as conn:
        for orig, res in results:
            if not res.get("ok"):
                continue
            if res["dns"]["mx_valid"]:
                counts["mx_ok"] += 1
            if res["osint_audit_log"]["fetched_urls"]:
                counts["site_ok"] += 1
            merged_dom = _merge_csv(orig["domains"], [res["domain"]] if res["domain"] else [])
            merged_em = _merge_csv(orig["emails"], res["extracted"]["emails"])
            merged_ph = normalize_phones(_merge_csv(orig["phones"], res["extracted"]["phones"]))
            merged_wa = normalize_phones(_merge_csv(orig["whatsapp"], res["extracted"]["whatsapp"]))
            if merged_dom != (orig["domains"] or ""):
                counts["gained_dom"] += 1
            if merged_em != (orig["emails"] or ""):
                counts["gained_email"] += 1
            if merged_ph != (orig["phones"] or ""):
                counts["gained_phone"] += 1
            try:
                old_soc = json.loads(orig["social_links"] or "{}") if orig["social_links"] else {}
                if not isinstance(old_soc, dict):
                    old_soc = {}
            except Exception:
                old_soc = {}
            before_keys = set(old_soc.keys())
            old_soc.update(res["extracted"]["socials"])
            if set(old_soc.keys()) != before_keys:
                counts["gained_social"] += 1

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
            counts["updated"] += 1
        conn.commit()
        conn.execute("INSERT INTO entities_fts(entities_fts) VALUES('rebuild')")
        conn.commit()
    return counts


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

    rows = _query_osint_candidates(target, limit, conglomerate, only_missing_socials)
    results = _run_osint_batch(rows, max_workers, deep_social_search)

    counts = {"updated": 0, "mx_ok": 0, "site_ok": 0, "gained_dom": 0, "gained_email": 0, "gained_phone": 0, "gained_social": 0}
    if not dry_run and results:
        counts = _persist_osint_batch(target, results, time.strftime("%Y-%m-%d %H:%M:%S"))

    return {
        "ok": True,
        "dry_run": dry_run,
        "processed": len(rows),
        "updated": counts["updated"],
        "mx_verified": counts["mx_ok"],
        "sites_fetched_tls": counts["site_ok"],
        "records_gaining_domain": counts["gained_dom"],
        "records_gaining_real_emails": counts["gained_email"],
        "records_gaining_real_phones": counts["gained_phone"],
        "records_gaining_real_socials": counts["gained_social"],
    }


TOOLS = {
    "osint_ready_stats": osint_ready_stats,
    "osint_single_entity": osint_single_entity,
    "osint_enrich_mau_db": osint_enrich_mau_db,
    "search_public_linkedin_executives": search_public_linkedin_executives,
}
