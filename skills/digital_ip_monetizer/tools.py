"""Skill 8: digital_ip_monetizer — Executive Playbook Extractor & 90-Min Clarity Session Funnel."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def extract_executive_playbook(
    topic: str,
    audience: str = "Mauritius & Indian Ocean SMEs",
    price_usd: int = 49,
    output_md: str = "",
) -> dict[str, Any]:
    """Convert a real-world IT leadership framework into a structured, publishable executive playbook."""
    md = f"""# {topic} — Executive Playbook
**Author:** Karuna Deven Pawaray (20+ Years IT Operations & Engineering Leadership, Mauritius)
**Target Reader:** {audience} | **Suggested Retail:** ${price_usd} USD / Rs {price_usd * 46:,} MUR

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


TOOLS = {
    "extract_executive_playbook": extract_executive_playbook,
    "build_clarity_session_funnel": build_clarity_session_funnel,
}
