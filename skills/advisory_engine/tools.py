"""Skill 2: advisory_engine — Anti-Coding Gatekeeper, EN/FR Fractional CTO SOW, and Vendor/PR Auditor."""

from __future__ import annotations

import re
from typing import Any

from copilot.voice_gate import apply_deven_voice

LOW_LEVERAGE_PATTERNS = [
    (r"\b(css|padding|margin|tailwind|button color|alignment|responsive fix)\b", "UI/CSS styling tweak"),
    (r"\b(crud|boilerplate|endpoint|migration script|form validation|unit test)\b", "Routine CRUD / boilerplate coding"),
    (r"\b(xcode|pod install|gradle|signing cert|provisioning profile)\b", "Mobile build-config wrestling (use Expo EAS cloud CI)"),
    (r"\b(debug|fix bug|hotfix|patch|refactor)\b", "Hands-on debugging"),
]

def filter_request(request: str) -> dict[str, Any]:
    """Anti-Coding Gatekeeper: flag low-leverage coding requests and emit a delegation spec for an AI agent or junior dev."""
    hits = [label for pat, label in LOW_LEVERAGE_PATTERNS if re.search(pat, request, re.IGNORECASE)]
    is_low_leverage = bool(hits)
    delegation_spec = (
        f"DELEGATION SPEC (Assign to AI Coding Agent / Junior Dev — DO NOT CODE MANUALLY)\n"
        f"- Objective: {request.strip()}\n"
        f"- Constraints: Windows 11 / Cloud CI only (no local Mac/Xcode); zero hardcoded secrets; multi-tenant config via tenant.config.json.\n"
        f"- Acceptance Criteria: Automated tests pass, diff reviewed in <=10 min during Executive Batching Window (09:30–12:30).\n"
    )
    return {
        "decision": "DELEGATE_DO_NOT_CODE" if is_low_leverage else "EXECUTIVE_APPROPRIATE",
        "flagged_reasons": hits,
        "reframed_role": "Architectural Reviewer / Technical Director" if is_low_leverage else "Strategic Executive",
        "delegation_prompt": delegation_spec if is_low_leverage else None,
        "delegation_spec": delegation_spec if is_low_leverage else None,
        "commercial_question": "Can this solution be stripped of client specifics and resold as a white-label module?",
    }

def build_fractional_cto_sow(
    client_name: str,
    monthly_hours: int = 10,
    retainer_mur: int = 60000,
    language: str = "both",
) -> dict[str, Any]:
    """Generate a bilingual (EN/FR) Fractional CTO Retainer & Statement of Work excluding hands-on coding."""

    # GUARDRAIL: Do not hallucinate data.
    safe_client = client_name.strip() if client_name.strip() else "[CLIENT_NAME_MISSING]"

    retainer_usd = round(retainer_mur / 46.0)
    retainer_eur = round(retainer_mur / 50.0)

    sow_en = f"""# Fractional CTO Advisory Agreement — {safe_client}
**Advisor:** Karuna Deven Pawaray (Technical Director & Fractional CTO — Strictly Capped at 3 Active Clients)
**Retainer:** Rs {retainer_mur:,} MUR / month (~${retainer_usd:,} USD / €{retainer_eur:,} EUR) | **Allocation:** Up to {monthly_hours} executive hours/month.

## Scope of Advisory (Included)
1. **Architecture & Roadmap Oversight:** Monthly technical direction, stack validation, cloud cost control.
2. **Vendor & Dev Team Governance:** Independent audit of agency quotes, GitHub PR risk reviews, milestone sign-offs.
3. **Security & Compliance Posture:** Mauritius Data Protection Act 2017 & GDPR readiness reviews.
4. **Executive Sync:** Scheduled inside the 09:30–12:30 MUT Executive Window (48h SLA on async reviews).

## Companion Executive & Strategic Tracks (Available Separately)
- **48-Hour IT Architecture & DPA 2017 Audit:** Rapid risk & cost diagnostic (Rs 35,000 flat fee).
- **14-Day White-Label Deployments:** Turnkey TravelTech, Med360, and automation IP rollouts.

## Commercial Settlement & Payment Rails
- **0%-Fee Binance Pay / USDT:** ID `1281989020`
- **PayPal / International Card (Beacons):** `https://beacons.ai/powerray`
- **MCB Juice (Mauritius):** `+230 5816 9420`

## Explicit Exclusions (Anti-Scope-Creep)
- **No hands-on routine coding**, CSS/UI fixes, or 24/7 on-call operational support.
- Execution is performed by client developers, vendors, or separately scoped productized modules.
"""

    sow_fr = f"""# Contrat de Direction Technique Externalisée (CTO Fractionnel) — {client_name}
**Conseiller :** Karuna Deven Pawaray (Directeur Technique / CTO Fractionnel — Plafonné à 3 Clients Actifs)
**Forfait Mensuel :** Rs {retainer_mur:,} MUR / mois (~{retainer_eur:,} € / {retainer_usd:,} $) | **Volume :** Jusqu'à {monthly_hours} heures de conseil/mois.

## Périmètre Inclus
1. **Architecture & Feuille de Route :** Validation technique, maîtrise des coûts cloud (Vercel/Supabase/Render).
2. **Audit Prestataires & Équipes :** Revue indépendante des devis, revues de risques sur les livrables/PRs.
3. **Sécurité & Conformité :** Alignement Data Protection Act 2017 (Maurice) & RGPD.
4. **Fenêtre Exécutive :** Appels et revues planifiés entre 09h30 et 12h30 (MUT), SLA 48h ouvrées.

## Offres Exécutives & Stratégiques Complémentaires (Sur Devis Séparé)
- **Audit Architecture IT & DPA 2017 en 48h :** Diagnostic rapide des risques et coûts (Rs 35 000 forfait).
- **Déploiements Marque Blanche en 14 Jours :** Plateformes clés en main (TravelTech, Med360, automatisation).
- **Commande IA Exécutive Personnelle :** Jumeau Numérique IA Privé pour PDG et Dirigeants d'Influence.
- **Appel Ouvert aux Investisseurs :** IA Neurale 100 % Mauricienne construite de zéro (partenariat stratégique).

## Modalités de Règlement
- **Binance Pay / USDT (0 % de frais) :** ID `1281989020`
- **PayPal / Carte Internationale (Beacons) :** `https://beacons.ai/powerray`
- **MCB Juice (Maurice) :** `+230 5816 9420`

## Exclusions Explicites
- **Aucun développement opérationnel de routine**, correction CSS ou astreinte 24/7.
"""
    res: dict[str, Any] = {
        "client": client_name,
        "monthly_hours": monthly_hours,
        "pricing": {"mur": retainer_mur, "usd": retainer_usd, "eur": retainer_eur},
        "payment_rails": {
            "binance_pay_usdt": "0%-Fee Binance Pay / USDT (ID: 1281989020)",
            "paypal_card": "PayPal / Card via Beacons (https://beacons.ai/powerray)",
            "mcb_juice": "MCB Juice (+230 5816 9420)",
        },
    }
    if language in ("en", "both"):
        g_en = apply_deven_voice(sow_en, context="sow_en")
        res["sow_en"] = g_en["text"]
        res["voice_audit_en"] = g_en["voice_audit"]
    if language in ("fr", "both"):
        g_fr = apply_deven_voice(sow_fr, context="sow_fr")
        res["sow_fr"] = g_fr["text"]
        res["voice_audit_fr"] = g_fr["voice_audit"]
    return res

def audit_vendor_proposal(proposal_text: str, quoted_cost_usd: float = 0.0, timeline_weeks: int = 0) -> dict[str, Any]:
    """Perform a blunt executive risk audit on a vendor quote, architecture proposal, or PR description."""
    low = proposal_text.lower()
    risks: list[dict[str, str]] = []

    checks = [
        ("vendor_lock_in", r"proprietary|closed source|licensed engine|custom cms|no source code", "HIGH", "Potential IP/vendor lock-in — insist on full Git repo ownership from Day 1."),
        ("over_engineering", r"kubernetes|microservices|kafka|multi-region|custom auth", "MEDIUM", "Likely over-engineered for SME scale — replace with Supabase + Vercel/Render to cut ops cost by 70%+."),
        ("security_compliance", r"dpa|gdpr|encryption|rls|row level security|backup|audit log", "HIGH_IF_MISSING", "No mention of Mauritius DPA 2017, GDPR, encryption, or Supabase RLS."),
        ("hidden_hosting_costs", r"aws|azure|gcp|dedicated server|managed enterprise", "MEDIUM", "Watch for unquoted cloud egress/DB tiers; demand a capped monthly hosting estimate."),
        ("ios_mac_dependency", r"xcode|macos|local mac", "LOW", "Requires macOS build machine — mandate Expo EAS / GitHub Actions cloud builds instead."),
    ]
    for code, pat, sev, msg in checks:
        matched = bool(re.search(pat, low))
        if sev == "HIGH_IF_MISSING":
            if not matched:
                risks.append({"category": code, "severity": "HIGH", "finding": msg})
        elif matched:
            risks.append({"category": code, "severity": sev, "finding": msg})

    if quoted_cost_usd > 15000 and timeline_weeks and timeline_weeks < 6:
        risks.append({"category": "timeline_cost_mismatch", "severity": "HIGH", "finding": f"${quoted_cost_usd:,.0f} quoted for {timeline_weeks} weeks suggests inflated billing or rushed scope."})

    verdict = "REJECT / RENEGOTIATE" if any(r["severity"] == "HIGH" for r in risks) else "PROCEED WITH MILESTONE GATES"
    return {
        "verdict": verdict,
        "risk_count": len(risks),
        "risks": risks,
        "executive_questions_for_vendor": [
            "Who owns the Git repository, domain, and cloud accounts from Sprint 1?",
            "What is the exact monthly cloud bill at 1,000 and 10,000 monthly active users?",
            "Where is PII stored and how is Mauritius Data Protection Act 2017 compliance enforced?",
        ],
    }

TOOLS = {
    "filter_request": filter_request,
    "build_fractional_cto_sow": build_fractional_cto_sow,
    "audit_vendor_proposal": audit_vendor_proposal,
}
