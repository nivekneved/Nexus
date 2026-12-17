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
    """Draft a formal, warm, Professor-Frame outreach message (EN/FR) following Rules #5 & #6."""
    raw_name = contact_name.strip()
    parts = raw_name.split()
    last_name = parts[-1] if len(parts) > 1 else raw_name

    if last_name and last_name.lower() not in ("director", "manager", "ceo", "lead"):
        salutation_en = f"Dear Mr./Ms. {last_name}"
        salutation_fr = f"Monsieur/Madame {last_name}"
    else:
        salutation_en = "Dear Director"
        salutation_fr = "Monsieur, Madame la Direction"

    ind_label = industry.replace("_", " ")
    offer_key = (offer or "48h_audit").strip().lower()

    if "audit" in offer_key:
        topic_en = f"a brief 48-hour IT cost and vendor risk checklist for {ind_label} leaders in Mauritius"
        topic_fr = "une courte grille d'évaluation de 48 heures sur les coûts informatiques et les risques fournisseurs pour les entreprises à Maurice"
    elif any(k in offer_key for k in ("white", "travel", "med", "14")):
        topic_en = f"a simple turnkey booking and client automation workflow for {ind_label} teams in Mauritius"
        topic_fr = "un outil simple d'automatisation client et opérationnelle clé en main pour les entreprises à Maurice"
    else:
        topic_en = f"a practical automation and cost-control workflow for {ind_label} businesses in Mauritius"
        topic_fr = "une approche simple d'automatisation et de maîtrise des coûts pour les entreprises à Maurice"

    msg_en = f"""{salutation_en},

I hope this message finds you well.

I am refining {topic_en} using aiDeven — the first 100% Mauritian-first sovereign AI — and I would genuinely value your expert advice.

Given your leadership at {company}, you see the real operational bottlenecks and hidden costs far better than any outsider.

Would you be open to glancing at a brief one-page outline and telling me what you think is missing or impractical?

Even a short reply or a 10-minute conversation at your convenience would be deeply appreciated.

Respectfully,
Karuna Deven Pawaray
Creator of aiDeven — Mauritius"""

    msg_fr = f"""{salutation_fr},

J'espère que ce message vous trouve en bonne santé.

Je peaufine actuellement {topic_fr} avec aiDeven — la première IA souveraine 100 % mauricienne — et votre avis d'expert me serait précieux.

Grâce à votre expérience au sein de {company}, vous voyez bien mieux que quiconque les vrais freins opérationnels et les coûts cachés du terrain.

Seriez-vous disposé(e) à jeter un bref regard sur une synthèse d'une page pour me dire ce qui vous semble manquer ou perfectible ?

Même une courte réponse ou un échange de dix minutes selon vos disponibilités serait très apprécié.

Respectueusement,
Karuna Deven Pawaray
Créateur d'aiDeven — Maurice"""

    res: dict[str, Any] = {"contact": raw_name, "company": company, "offer": offer}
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
