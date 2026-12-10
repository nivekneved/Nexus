"""Skill 5: rapid_cashflow_hunter — EN/FR Warm Outreach, 48h IT Audit Packager, 14-Day White-Label Pitch."""

from __future__ import annotations

from typing import Any


def draft_warm_outreach(
    contact_name: str,
    company: str,
    industry: str = "travel_agency",
    offer: str = "48h_audit",
    language: str = "both",
) -> dict[str, Any]:
    """Draft a hyper-personalized, 4-sentence executive warm-network message (EN/FR)."""
    offer_map_en = {
        "48h_audit": "a fixed-fee 48-hour IT Architecture & Vendor Risk Audit",
        "whatsapp_addon": "our turnkey WhatsApp automated booking & follow-up add-on (deployed in 14 days)",
        "triage_portal": "our ready-to-deploy Medical 360 patient triage portal (DPA 2017 compliant)",
    }
    offer_map_fr = {
        "48h_audit": "un Audit Express 48h d'Architecture IT & Risques Prestataires à tarif fixe",
        "whatsapp_addon": "notre module WhatsApp automatisé de réservations et relances (déployé en 14 jours)",
        "triage_portal": "notre portail de triage patients Medical 360 clé en main (conforme DPA 2017)",
    }
    en_offer = offer_map_en.get(offer, offer)
    fr_offer = offer_map_fr.get(offer, offer)

    msg_en = (
        f"Hi {contact_name}, hope you and the {company} team are doing well. "
        f"After 20+ years leading IT operations in Mauritius, I now work exclusively with a maximum of 3 leadership teams at a time on high-leverage technical oversight and turnkey automation. "
        f"For {industry.replace('_', ' ')} operators, I currently have one slot this month for {en_offer} — zero long agency build cycles. "
        f"Would a quick 15-minute call during my 09:30–12:30 window this week make sense?"
    )
    msg_fr = (
        f"Bonjour {contact_name}, j'espère que vous et l'équipe de {company} allez bien. "
        f"Après plus de 20 ans en direction informatique à Maurice, j'accompagne désormais au maximum 3 équipes dirigeantes à la fois sur l'audit technique et l'automatisation clé en main. "
        f"J'ai un créneau disponible ce mois-ci pour {fr_offer} adapté à {company}, sans longs cycles de développement. "
        f"Un échange rapide de 15 minutes entre 09h30 et 12h30 cette semaine vous conviendrait-il ?"
    )
    res: dict[str, Any] = {"contact": contact_name, "company": company, "offer": offer}
    if language in ("en", "both"):
        res["message_en"] = msg_en
    if language in ("fr", "both"):
        res["message_fr"] = msg_fr
    return res


def package_48h_it_audit(
    client_name: str,
    focus_area: str = "architecture_and_vendor_risk",
    fee_mur: int = 35000,
) -> dict[str, Any]:
    """Package a flat-fee 48-hour IT Architecture & Vendor Risk Audit (executive review only, zero coding)."""
    return {
        "offer_name": f"48-Hour Executive IT Architecture & Vendor Risk Audit — {client_name}",
        "focus_area": focus_area,
        "pricing": {"mur": f"Rs {fee_mur:,} flat fee", "usd": f"${round(fee_mur / 46):,} USD", "eur": f"€{round(fee_mur / 50):,} EUR"},
        "payment_terms": "100% upfront before kickoff (MCB Juice / Bank Wire / PayPal)",
        "deven_effort_hours": 4.0,
        "deliverables": [
            "Day 1 (2h): Review current hosting bills, vendor quotes/contracts, repo health, and Mauritius DPA 2017 posture.",
            "Day 2 (2h): Deliver a 3-page Red/Amber/Green Executive Risk Scorecard + 90-day cost-reduction & delegation plan.",
            "30-minute Founder/Board Q&A inside the 09:30–12:30 Executive Window.",
        ],
        "upsell_path": "Credit 50% of the audit fee toward a Monthly Fractional CTO Retainer (Rs 60,000/mo) or 14-Day Turnkey Blueprint.",
    }


def customize_whitelabel_pitch(
    prospect_company: str,
    base_asset: str = "travellounge",
    language: str = "both",
) -> dict[str, Any]:
    """Adapt travellounge.mu, whatsapp-flight-addon, or med360.mu into a 14-day white-label proposal with capacity check."""
    from skills.bandwidth_guardian.tools import check_commitments

    cap = check_commitments(proposed_client=prospect_company, proposed_weekly_hours=3.0)
    assets = {
        "travellounge": ("TravelTech Booking & WhatsApp Flight Automation Suite", "Rs 85,000 setup + Rs 25,000/mo (~€1,700 setup + €500/mo)", "GOL IBE / Galileo iframe + automated WhatsApp quote/booking alerts"),
        "whatsapp_addon": ("WhatsApp Automated Flight & Booking Add-On", "Rs 45,000 setup + Rs 15,000/mo (~€900 setup + €300/mo)", "Meta Cloud API webhook + instant quote/booking notifications"),
        "med360": ("Medical 360 Encrypted Patient Triage Portal", "Rs 75,000 setup + Rs 20,000/mo (~€1,500 setup + €400/mo)", "Encrypted local persistence + Supabase RLS + clinic intake triage"),
    }
    key = base_asset.lower().replace("-", "_")
    title, price, scope = assets.get(key, (base_asset, "Rs 75,000 setup + Rs 20,000/mo", "White-label cloud portal"))
    en = (
        f"# 14-Day Turnkey Deployment Proposal for {prospect_company}\n"
        f"- **Proven Platform:** {title} ({scope})\n"
        f"- **Timeline:** Day 1–3 tenant branding (`tenant.config.json`) -> Day 4–10 staging & WhatsApp/Supabase wiring -> Day 14 go-live.\n"
        f"- **Investment:** {price} (vs. 6+ months and Rs 1.2M+ custom agency build).\n"
    )
    fr = (
        f"# Proposition de Déploiement Clé en Main en 14 Jours — {prospect_company}\n"
        f"- **Plateforme Éprouvée :** {title} ({scope})\n"
        f"- **Planning :** J1–J3 marque blanche (`tenant.config.json`) -> J4–J10 intégration & tests -> J14 mise en production.\n"
        f"- **Investissement :** {price} (au lieu de 6+ mois de développement sur mesure).\n"
    )
    out: dict[str, Any] = {
        "prospect": prospect_company,
        "base_asset": base_asset,
        "pricing": price,
        "capacity_check": {"decision": cap["decision"], "warnings": cap["warnings"]},
    }
    if language in ("en", "both"):
        out["proposal_en"] = en
    if language in ("fr", "both"):
        out["proposal_fr"] = fr
    return out


TOOLS = {
    "draft_warm_outreach": draft_warm_outreach,
    "package_48h_it_audit": package_48h_it_audit,
    "customize_whitelabel_pitch": customize_whitelabel_pitch,
}
