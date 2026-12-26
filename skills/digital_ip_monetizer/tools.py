"""Skill 8: digital_ip_monetizer — Executive Playbook Extractor & 90-Min Clarity Session Funnel."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from copilot.voice_gate import apply_deven_voice

def extract_executive_playbook(
    topic: str,
    audience: str = "Mauritius & Indian Ocean SMEs",
    price_usd: int = 49,
    output_md: str = "",
) -> dict[str, Any]:
    """Convert a real-world IT leadership framework into a structured, publishable executive playbook."""
    # GUARDRAIL: Do not hallucinate topics.
    safe_topic = topic.strip() if topic.strip() else "[TOPIC_MISSING]"

    md = f"""# {safe_topic} — Executive Playbook
**Author:** Karuna Deven Pawaray (20+ Years IT Operations & Engineering Leadership, Mauritius)
**Target Reader:** {audience.strip()}
 {audience} | **Suggested Retail:** ${price_usd} USD / Rs {price_usd * 46:,} MUR

## 1. Executive Problem Statement
Why SMEs lose 30–60% of their IT budgets to vendor lock-in, unvetted agency quotes, and over-engineered stacks.

## 2. The 5-Point Governance Framework
1. **Repository & Cloud Sovereignty:** Client owns Git, domain, and Supabase/Vercel accounts from Day 1.
2. **Outcome-Based Milestones:** Never pay hourly for discovery; tie every tranche to a working staging URL.
3. **Compliance by Design:** Mauritius Data Protection Act 2017 & GDPR checklist (RLS, encryption, backups).
4. **AI-First Delegation:** Separate high-level architecture from routine coding executed by AI agents or junior devs.
5. **Exit & Handover Readiness:** Every system ships with `ARCHITECTURE.md` and `tenant.config.json`.

## 3. Ready-to-Use Board Checklist
- [ ] Monthly cloud bill capped and reviewed
- [ ] Zero hardcoded credentials in source
- [ ] Automated daily DB backup tested
- [ ] Clear 14-day vendor replacement path
"""
    if output_md:
        out = Path(output_md)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(md, encoding="utf-8")
    return {"topic": topic, "audience": audience, "price_usd": price_usd, "written_to": output_md or None, "playbook_md": md}

def build_clarity_session_funnel(
    session_title: str = "90-Minute Executive Clarity & Architecture Session",
    fee_mur: int = 18000,
    language: str = "both",
) -> dict[str, Any]:
    """Build a premium 90-minute consultation funnel with mandatory pre-call intake form."""
    intake_questions = [
        "1. What single technical, vendor, or AI decision is costing you the most money or time right now?",
        "2. Attach any vendor quotes, architecture diagrams, or monthly cloud invoices 24h before the session.",
        "3. What is your target budget ceiling and desired go-live date?",
        "4. Who is the final decision-maker attending the 90-minute call?",
    ]
    en_offer = (
        f"# {session_title}\n"
        f"**Fee:** Rs {fee_mur:,} MUR (~${round(fee_mur / 46):,} USD / €{round(fee_mur / 50):,} EUR) — Paid in advance.\n"
        f"**Schedule:** Strictly inside the 09:30–12:30 MUT Executive Window.\n"
        f"**Output:** Written 1-page Decision Memo + Risk Scorecard delivered within 24 hours.\n"
    )
    fr_offer = (
        f"# Session Stratégique & Architecture (90 Minutes)\n"
        f"**Tarif :** Rs {fee_mur:,} MUR (~{round(fee_mur / 50):,} €) — Règlement avant la session.\n"
        f"**Créneau :** Fenêtre Exécutive 09h30–12h30 (MUT).\n"
        f"**Livrable :** Mémo de Décision 1 page + Grille de Risques remis sous 24h.\n"
    )
    fr_offer = (
        f"# Session Stratégique & Architecture (90 Minutes)\n"
        f"**Tarif :** Rs {fee_mur:,} MUR (~{round(fee_mur / 50):,} €) — Règlement avant la session.\n"
        f"**Créneau :** Fenêtre Exécutive 09h30–12h30 (MUT).\n"
        f"**Livrable :** Mémo de Décision 1 page + Grille de Risques remis sous 24h.\n"
    )
    out: dict[str, Any] = {
        "session_title": session_title,
        "pricing": {"mur": fee_mur, "usd": round(fee_mur / 46), "eur": round(fee_mur / 50)},
        "pre_call_intake_form": intake_questions,
    }
    if language in ("en", "both"):
        out["offer_en"] = en_offer
    if language in ("fr", "both"):
        out["offer_fr"] = fr_offer
    return out

def generate_enterprise_msa(
    client_name: str,
    total_fee_mur: int = 250000,
    term_months: int = 12,
    language: str = "both",
) -> dict[str, Any]:
    """Generate a Master Services Agreement (MSA) for High-Ticket B2B Deal Closures."""
    safe_client = client_name.strip() if client_name.strip() else "[CLIENT_NAME_MISSING]"
    usd_val = round(total_fee_mur / 46.0)

    en_msa = (
        f"# MASTER SERVICES AGREEMENT (MSA)\n\n*Conformed under the Laws of the Republic of Mauritius & Data Protection Act 2017*\n\n"
        f"**Effective Date:** [DATE]\n"
        f"**Between:** Karuna Deven Pawaray (hereinafter \"Consultant\") and {safe_client} (hereinafter \"Client\").\n\n"
        f"## 1. Scope of Engagement\n"
        f"Consultant shall deliver Turnkey Architecture Deployment, Fractional CTO oversight, and ongoing strategic advisory as defined in the attached Statement of Work (SOW) for a term of {term_months} months.\n\n"
        f"## 2. Commercial Terms & Payment\n"
        f"Total Engagement Value: Rs {total_fee_mur:,} MUR (~${usd_val:,} USD).\n"
        f"Invoicing via Stripe/Bank Wire. 50% deposit required prior to kickoff. Balance due upon milestone sign-off. Work pauses on net-15 past-due accounts.\n\n"
        f"## 3. Intellectual Property (IP)\n"
        f"Client retains full IP rights to bespoke business logic. Consultant retains rights to pre-existing framework modules (`tenant.config.json` scaffolding) licensed non-exclusively to Client.\n\n"
        f"## 4. Compliance & Data Sovereignty\n"
        f"All infrastructure deployments shall comply strictly with the Mauritius Data Protection Act 2017 (DPA 2017) and GDPR where applicable. Consultant shall not retain PII post-deployment.\n\n"
        f"## 5. Jurisdiction\n"
        f"This agreement shall be governed by the laws of the Republic of Mauritius.\n"
    )

    fr_msa = (
        f"# CONTRAT CADRE DE PRESTATION DE SERVICES (MSA)\n\n"
        f"**Date d'Effet :** [DATE]\n"
        f"**Entre :** Karuna Deven Pawaray (ci-après \"Le Consultant\") et {safe_client} (ci-après \"Le Client\").\n\n"
        f"## 1. Objet de la Mission\n"
        f"Le Consultant fournira un déploiement d'architecture clé en main et/ou une supervision technique (CTO Fractionnel) pour une durée de {term_months} mois.\n\n"
        f"## 2. Conditions Financières\n"
        f"Valeur totale : Rs {total_fee_mur:,} MUR (~${usd_val:,} USD).\n"
        f"Facturation via Stripe/Virement bancaire. Acompte de 50 % exigé avant démarrage. Le solde est dû à la validation des jalons.\n\n"
        f"## 3. Propriété Intellectuelle (PI)\n"
        f"Le Client détient l'intégralité de la PI sur sa logique métier. Le Consultant conserve la PI de ses modules génériques, licenciés au Client de façon non-exclusive.\n\n"
        f"## 4. Conformité & Souveraineté des Données\n"
        f"Les déploiements respectent strictement le Data Protection Act 2017 (DPA Maurice) et le RGPD. Le Consultant ne conservera aucune donnée personnelle post-déploiement.\n\n"
        f"## 5. Juridiction\n"
        f"Ce contrat est régi par les lois de la République de Maurice.\n"
    )

    out: dict[str, Any] = {
        "client": safe_client,
        "total_fee_mur": total_fee_mur,
        "term_months": term_months,
    }
    if language in ("en", "both"):
        g_en = apply_deven_voice(en_msa, context="msa_en")
        out["msa_en"] = g_en["text"]
        out["voice_audit_en"] = g_en["voice_audit"]
    if language in ("fr", "both"):
        g_fr = apply_deven_voice(fr_msa, context="msa_fr")
        out["msa_fr"] = g_fr["text"]
        out["voice_audit_fr"] = g_fr["voice_audit"]
    return out

TOOLS = {
    "extract_executive_playbook": extract_executive_playbook,
    "build_clarity_session_funnel": build_clarity_session_funnel,
    "generate_enterprise_msa": generate_enterprise_msa,
}
