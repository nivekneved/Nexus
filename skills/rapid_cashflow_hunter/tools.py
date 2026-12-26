"""Skill 13: rapid_cashflow_hunter — 7-to-21 Day B2B Cash Flow Engine (Deven Partner Voice)."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from nexus.core.db_path import get_mau_db_path
from skills.bandwidth_guardian.tools import check_commitments
from copilot.voice_gate import apply_deven_voice

DB_PATH = get_mau_db_path()

MCB_PRIMARY = "MCB Pamela Pawaray · 000450431134"
MCB_SECONDARY = "MCB Deven Pawaray · 000443260370 (IBAN MU57MCBL0944000443260370000MUR · SWIFT MCBLMUMU)"
LIVE_PROOF = [
    "travellounge.mu (Travel & WhatsApp AI Flight Concierge)",
    "ennrevennsourir.org (ADIT Foundation / ERES Platform)",
    "med360.mu (Healthcare / Medical Portal)",
]


def _get_conn(db_path: Path | None = None) -> sqlite3.Connection | None:
    p = db_path or DB_PATH
    if not p.exists():
        return None
    conn = sqlite3.connect(str(p))
    conn.row_factory = sqlite3.Row
    return conn


def _lookup_entity(company: str, db_path: Path | None = None) -> dict[str, Any] | None:
    conn = _get_conn(db_path)
    if not conn or not company.strip():
        return None
    try:
        q = f"%{company.strip()}%"
        row = conn.execute(
            """SELECT id, legal_name, district, domains, emails, phones, whatsapp, executive_title
               FROM entities
               WHERE legal_name LIKE ? OR domains LIKE ?
               ORDER BY CASE WHEN emails != '' AND emails IS NOT NULL THEN 0 ELSE 1 END, id ASC
               LIMIT 1""",
            (q, q),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def _lookup_product(base_asset: str, db_path: Path | None = None) -> dict[str, Any] | None:
    conn = _get_conn(db_path)
    if not conn or not base_asset.strip():
        return None
    try:
        q = f"%{base_asset.strip()}%"
        row = conn.execute(
            """SELECT id, name, type, domain, client, tech_stack, status,
                      setup_fee_mur, retainer_mur, buyout_mur, pitch_en, pitch_fr
               FROM products_catalog
               WHERE name LIKE ? OR domain LIKE ? OR client LIKE ?
               LIMIT 1""",
            (q, q, q),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def hunt_rapid_cashflow_leads(
    sector: str = "",
    limit: int = 10,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Scan mau.db for fastest 7-to-21 day cashflow targets: unpaid invoices first, then verified B2B leads."""
    conn = _get_conn(db_path)
    if not conn:
        return {"ok": False, "error": f"Database not found at {db_path or DB_PATH}"}
    lim = max(1, min(int(limit or 10), 50))
    try:
        unpaid_rows = conn.execute(
            """SELECT doc_number, doc_type, client_name, client_email, total_mur, status, due_date
               FROM financial_documents
               WHERE LOWER(COALESCE(status, '')) NOT IN ('paid', 'cancelled', 'void')
               ORDER BY total_mur DESC, due_date ASC
               LIMIT ?""",
            (lim,),
        ).fetchall()
        unpaid = [dict(r) for r in unpaid_rows]

        params: list[Any] = []
        where_clauses = [
            "(COALESCE(emails, '') != '' OR COALESCE(whatsapp, '') != '' OR COALESCE(phones, '') != '')",
            "COALESCE(domains, '') != ''",
            "legal_name NOT LIKE 'Enterprise Client #%'",
            "domains NOT LIKE 'client%.mu%'",
        ]
        if sector.strip():
            where_clauses.append("(LOWER(legal_name) LIKE ? OR LOWER(COALESCE(corporate_story, '')) LIKE ? OR LOWER(COALESCE(domains, '')) LIKE ?)")
            s = f"%{sector.strip().lower()}%"
            params.extend([s, s, s])

        sql = f"""
            SELECT id, legal_name, district, domains, emails, phones, whatsapp, executive_title, enrichment_confidence
            FROM entities
            WHERE {' AND '.join(where_clauses)}
            ORDER BY COALESCE(enrichment_confidence, 0) DESC,
                     CASE WHEN COALESCE(whatsapp, '') != '' THEN 0 ELSE 1 END,
                     CASE WHEN COALESCE(emails, '') != '' THEN 0 ELSE 1 END,
                     id ASC
            LIMIT ?
        """
        params.append(lim)
        prospects = [dict(r) for r in conn.execute(sql, params).fetchall()]

        products = [
            dict(r)
            for r in conn.execute(
                """SELECT id, name, type, domain, setup_fee_mur, retainer_mur, buyout_mur, status
                   FROM products_catalog
                   WHERE LOWER(COALESCE(type, '')) IN ('web app', 'webapp', 'saas', 'platform')
                   ORDER BY setup_fee_mur DESC"""
            ).fetchall()
        ]

        return {
            "ok": True,
            "sector_filter": sector or "all",
            "immediate_collections": unpaid,
            "immediate_collections_total_mur": sum(float(u.get("total_mur") or 0) for u in unpaid),
            "warm_b2b_prospects": prospects,
            "turnkey_assets_ready_to_pitch": products,
            "settlement_accounts": [MCB_PRIMARY, MCB_SECONDARY],
        }
    finally:
        conn.close()


def draft_warm_outreach(
    contact_name: str,
    company: str,
    industry: str = "travel_agency",
    offer: str = "48h_audit",
    language: str = "both",
) -> dict[str, Any]:
    """Draft direct, zero-fluff Deven-voice EN/FR outreach citing live Mauritian systems."""
    entity = _lookup_entity(company)
    domain_note = f" ({entity['domains']})" if entity and entity.get("domains") else ""

    offer_angles_en = {
        "48h_audit": (
            f"I run 48-hour architecture & cost audits for {industry.replace('_', ' ')} teams in Mauritius — "
            f"fixing slow vendor handoffs, bloated cloud bills, and manual WhatsApp/email bottlenecks in 2 days flat (Rs 35,000 fixed)."
        ),
        "whitelabel": (
            f"Instead of spending 6 months and Rs 500k+ building from scratch, we can deploy our proven {industry.replace('_', ' ')} "
            f"engine (live in production on travellounge.mu and med360.mu) under your brand in 14 days."
        ),
    }
    offer_angles_fr = {
        "48h_audit": (
            f"Je réalise des audits architecture & coûts en 48h pour les équipes {industry.replace('_', ' ')} à Maurice — "
            f"pour couper les goulots WhatsApp/email et sécuriser vos systèmes sans bloquer vos opérations (forfait Rs 35,000)."
        ),
        "whitelabel": (
            f"Plutôt que de passer 6 mois et Rs 500k+ à tout coder de zéro, on peut déployer notre moteur déjà en production "
            f"(travellounge.mu / med360.mu) sous votre marque en 14 jours."
        ),
    }

    angle_en = offer_angles_en.get(offer, offer_angles_en["48h_audit"])
    angle_fr = offer_angles_fr.get(offer, offer_angles_fr["48h_audit"])

    raw_en = (
        f"Hi {contact_name},\n\n"
        f"Deven Pawaray here — I architect production web apps and AI booking/automation systems here in Mauritius "
        f"(travellounge.mu, ennrevennsourir.org, med360.mu).\n\n"
        f"Looking at {company}{domain_note}: {angle_en}\n\n"
        f"If this is on your radar this week, reply with a time for a 15-minute call — I'll show you the live system directly, no slide deck.\n\n"
        f"— Deven"
    )
    raw_fr = (
        f"Bonjour {contact_name},\n\n"
        f"Deven Pawaray — j'architecture des plateformes web et automatisations IA en production à Maurice "
        f"(travellounge.mu, ennrevennsourir.org, med360.mu).\n\n"
        f"Pour {company}{domain_note} : {angle_fr}\n\n"
        f"Si c'est d'actualité cette semaine, donnez-moi un créneau de 15 minutes — je vous montre le système en direct, sans blabla.\n\n"
        f"— Deven"
    )

    msg_en_res = apply_deven_voice(raw_en)
    msg_fr_res = apply_deven_voice(raw_fr)

    out: dict[str, Any] = {
        "contact": contact_name,
        "company": company,
        "offer": offer,
        "matched_db_entity": entity,
        "whatsapp_opener_en": f"Hi {contact_name}, Deven here (built travellounge.mu & med360.mu). Quick question for {company}: open to a 15-min live demo of our {offer.replace('_', ' ')} this week?",
        "whatsapp_opener_fr": f"Bonjour {contact_name}, c'est Deven (travellounge.mu / med360.mu). Dispo 15 min cette semaine pour voir en direct notre {offer.replace('_', ' ')} pour {company} ?",
    }
    if language in ("en", "both"):
        out["message_en"] = msg_en_res["text"]
        out["voice_audit_en"] = msg_en_res["voice_audit"]
    if language in ("fr", "both"):
        out["message_fr"] = msg_fr_res["text"]
        out["voice_audit_fr"] = msg_fr_res["voice_audit"]
    return out


def package_48h_it_audit(
    client_name: str,
    focus_area: str = "architecture_and_vendor_risk",
    fee_mur: int = 35000,
) -> dict[str, Any]:
    """Package a high-margin 48-hour executive IT audit with real MCB settlement terms."""
    capacity = check_commitments(proposed_client=client_name, proposed_weekly_hours=4.0)
    return {
        "offer_name": f"48-Hour Executive Architecture & Risk Audit — {client_name}",
        "focus_area": focus_area,
        "pricing": f"Rs {fee_mur:,} MUR (Fixed Fee · 0% Surprise)",
        "payment_terms": f"100% upfront via MCB Juice / Bank Transfer ({MCB_PRIMARY} or {MCB_SECONDARY})",
        "deven_effort_hours": 4.0,
        "capacity_check": capacity,
        "live_proof": LIVE_PROOF,
        "deliverables": [
            "1. Production Stack, Security & Vendor Dependency X-Ray (DNS/TLS/API/DB bottlenecks)",
            "2. Immediate Cost-Cut & Automation Map (WhatsApp, billing, and manual ops savings in MUR)",
            "3. 30-Day Prioritized Fix Roadmap + 30-Minute Executive Walkthrough",
        ],
        "upsell_path": "Convert audit into Rs 150,000–250,000 turnkey build or Rs 20,000/mo fractional CTO retainer (audit fee credited if signed within 14 days).",
    }


def customize_whitelabel_pitch(
    prospect_company: str,
    base_asset: str = "travellounge",
    language: str = "both",
) -> dict[str, Any]:
    """Build a 14-day turnkey white-label pitch grounded in real mau.db product data."""
    cap = check_commitments(proposed_client=prospect_company, proposed_weekly_hours=3.0)
    product = _lookup_product(base_asset)
    entity = _lookup_entity(prospect_company)

    setup_mur = int(product["setup_fee_mur"]) if product and product.get("setup_fee_mur") else 150000
    retainer_mur = int(product["retainer_mur"]) if product and product.get("retainer_mur") else 15000
    buyout_mur = int(product["buyout_mur"]) if product and product.get("buyout_mur") else 350000
    stack = product["tech_stack"] if product and product.get("tech_stack") else "FastAPI / React / SQLite / Supabase"
    live_domain = product["domain"] if product and product.get("domain") else "travellounge.mu"

    out: dict[str, Any] = {
        "prospect": prospect_company,
        "base_asset": base_asset,
        "matched_product": product,
        "matched_db_entity": entity,
        "pricing": f"Rs {setup_mur:,} MUR setup (14-day go-live) + Rs {retainer_mur:,} MUR/mo SLA (or Rs {buyout_mur:,} MUR full IP buyout)",
        "settlement": MCB_PRIMARY,
        "capacity_check": cap,
    }
    if language in ("en", "both"):
        out["proposal_en"] = (
            f"### {prospect_company} — 14-Day Turnkey Platform Deployment\n"
            f"- **Proven Production Base:** Live on `{live_domain}` ({stack})\n"
            f"- **Go-Live Timeline:** 14 calendar days with your domain, branding, and MCB/payment flow\n"
            f"- **Commercial Terms:** Rs {setup_mur:,} MUR setup + Rs {retainer_mur:,} MUR/mo SLA (or Rs {buyout_mur:,} MUR full source buyout)\n"
            f"- **Settlement:** {MCB_PRIMARY}"
        )
    if language in ("fr", "both"):
        out["proposal_fr"] = (
            f"### {prospect_company} — Déploiement Clé-en-Main en 14 Jours\n"
            f"- **Base Prouvée en Production :** Active sur `{live_domain}` ({stack})\n"
            f"- **Mise en Ligne :** 14 jours calendaires avec votre domaine, marque et flux MCB/paiement\n"
            f"- **Tarif :** Rs {setup_mur:,} MUR installation + Rs {retainer_mur:,} MUR/mois SLA (ou rachat IP complet Rs {buyout_mur:,} MUR)\n"
            f"- **Règlement :** {MCB_PRIMARY}"
        )
    return out


TOOLS = {
    "hunt_rapid_cashflow_leads": hunt_rapid_cashflow_leads,
    "draft_warm_outreach": draft_warm_outreach,
    "package_48h_it_audit": package_48h_it_audit,
    "customize_whitelabel_pitch": customize_whitelabel_pitch,
}
