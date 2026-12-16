"""Skill 9: content_studio — Local Brand Brief, Viral Hooks, Post Writer/Grader, 5-Day Repurposer & 9:16 Video Storyboarder."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

BRAND_BRIEF_PATH = Path(__file__).resolve().parent.parent.parent / "copilot" / "brand_brief.json"

DEFAULT_BRAND_BRIEF = {
    "owner": "Karuna Deven Pawaray",
    "positioning": "Strategic Partner & Sovereign Enterprise Architect (20+ yrs IT Leadership, Mauritius) | Creator of aiDeven (First 100% Mauritian-First Sovereign AI)",
    "audience": "Boards of Directors, CEOs, and Operations Directors of Top-Tier Enterprises, DMCs, and Medical Groups in Mauritius and the Indian Ocean",
    "voice": "Authoritative, consultative, highly analytical, boardroom-ready, zero-fluff, bilingual (EN/FR) with native Kreol grounding",
    "core_offers": [
        "Enterprise Sovereign AI Deployment & Custom Agentic Workflows (Rs 1M+)",
        "Fractional CTO Retainer & Board-Level Advisory (Rs 60,000/mo)",
        "Turnkey Commercial Asset Buyouts (TravelTech, Med360, Automation IPs)",
        "Executive IT Architecture & Vendor Risk Audits (Rs 35,000 flat fee)",
    ],
    "default_cta": "Contact me directly via LinkedIn or WhatsApp (+230 5816 9420) to arrange a confidential Board Briefing or Executive Sync.",
}


def get_or_update_brand_brief(
    audience: str = "",
    voice: str = "",
    core_offers: str = "",
    cta: str = "",
) -> dict[str, Any]:
    """Load or update Deven's persistent Brand Brief shared across all aiDeven skills."""
    if BRAND_BRIEF_PATH.exists():
        brief = json.loads(BRAND_BRIEF_PATH.read_text(encoding="utf-8"))
    else:
        brief = dict(DEFAULT_BRAND_BRIEF)

    changed = False
    if audience.strip():
        brief["audience"] = audience.strip()
        changed = True
    if voice.strip():
        brief["voice"] = voice.strip()
        changed = True
    if core_offers.strip():
        brief["core_offers"] = [x.strip() for x in core_offers.split("|") if x.strip()]
        changed = True
    if cta.strip():
        brief["default_cta"] = cta.strip()
        changed = True

    if changed or not BRAND_BRIEF_PATH.exists():
        BRAND_BRIEF_PATH.parent.mkdir(parents=True, exist_ok=True)
        BRAND_BRIEF_PATH.write_text(json.dumps(brief, indent=2, ensure_ascii=False), encoding="utf-8")

    return {"ok": True, "updated": changed, "brand_brief": brief}


def generate_viral_hooks(topic: str, platform: str = "linkedin", language: str = "both") -> dict[str, Any]:
    """Generate 6 proven executive hook structures (EN/FR) for a topic."""
    hooks_en = [
        f"Most SMEs in Mauritius waste 40% of their IT budget on {topic} — here's the 48-hour fix.",
        f"After 20+ years in IT leadership, I stopped writing custom code for {topic}. Here's what works 10x faster:",
        f"Unpopular truth for founders: your vendor doesn't want you to know this about {topic}.",
        f"How to deploy {topic} in 14 days for a fraction of agency cost (without lock-in):",
        f"3 red flags I catch in almost every {topic} quote I audit:",
        f"Before you sign a Rs 1M+ contract for {topic}, ask these 3 executive questions.",
    ]
    hooks_fr = [
        f"La plupart des PME à Maurice perdent 40 % de leur budget IT sur {topic} — voici le correctif en 48h.",
        f"Après 20+ ans en direction IT, j'ai arrêté le code sur mesure pour {topic}. Voici ce qui fonctionne 10x plus vite :",
        f"Vérité peu populaire : votre prestataire ne veut pas que vous sachiez ceci sur {topic}.",
        f"Déployer {topic} en 14 jours sans dépendance prestataire : la méthode exécutive.",
        f"3 signaux d'alerte que je détecte dans presque chaque devis {topic} :",
        f"Avant de signer un contrat pour {topic}, posez ces 3 questions stratégiques.",
    ]
    out: dict[str, Any] = {"topic": topic, "platform": platform}
    if language in ("en", "both"):
        out["hooks_en"] = hooks_en
    if language in ("fr", "both"):
        out["hooks_fr"] = hooks_fr
    return out


def _grade_post_text(text: str) -> dict[str, Any]:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    first = lines[0] if lines else ""
    words = len(text.split())
    score = 50
    notes: list[str] = []

    if 6 <= len(first.split()) <= 20:
        score += 15
    else:
        notes.append("Tighten opening hook to 8–18 words for instant scroll-stop.")

    if re.search(r"\d+|%|Rs|\$|€|14|48", text):
        score += 15
    else:
        notes.append("Add a concrete number (hours saved, 14 days, 48h, or MUR/USD ROI).")

    if re.search(r"(?i)reply|comment|dm|message|book|audit|window|écrivez|commentez|répondez", text):
        score += 10
    else:
        notes.append("Add one clear executive CTA at the end.")

    if 45 <= words <= 220:
        score += 10
    else:
        notes.append(f"Current length is {words} words; sweet spot is 60–180 words.")

    # Enforce Deven's short-paragraph rule (no walls of text)
    long_paras = [p for p in text.split("\n\n") if len(p.split()) > 35]
    if long_paras:
        score -= 10
        notes.append("Break long blocks into crisp 1–2 sentence paragraphs (Deven's minimalist rule).")

    # Enforce 100% aiDeven brand rule (zero third-party AI leaks)
    third_party = re.findall(r"(?i)\b(gemini|ollama|claude|openai|chatgpt|blotato|ruflo|artex|mau-ai|kingsley)\b", text)
    if third_party:
        score -= 25
        notes.append(f"Remove third-party/legacy brand mentions: {', '.join(sorted(set(third_party)))}.")

    fluff = re.findall(r"(?i)\b(delve|synergy|game-changer|revolutionary|unleash|tapestry|in today's fast-paced)\b", text)
    if fluff:
        score -= 10 * len(fluff)
        notes.append(f"Remove buzzword fluff: {', '.join(set(fluff))}.")

    score = max(0, min(100, score))
    grade = "A+" if score >= 90 else ("A" if score >= 80 else ("B" if score >= 70 else "C — Needs Rewrite"))
    return {"score": score, "grade": grade, "word_count": words, "improvements": notes or ["Strong executive post — ready to publish."]}


def write_and_grade_post(
    topic: str,
    platform: str = "linkedin",
    draft: str = "",
    language: str = "both",
) -> dict[str, Any]:
    """Write a platform-ready executive post (or grade an existing draft) on a 0–100 rubric."""
    brief = get_or_update_brand_brief()["brand_brief"]
    post_en = draft.strip() or (
        f"Most Mauritius SMEs overpay by 40%+ on {topic}.\n\n"
        f"After 20+ years in IT leadership — and building aiDeven, the first 100% Mauritian-first AI — here is my 3-step fix:\n\n"
        f"1. Own your code, domain, and cloud bill from Day 1.\n"
        f"2. Audit vendor quotes and Mauritius DPA 2017 risks in 48 hours.\n"
        f"3. Deploy proven white-label systems in 14 days.\n\n"
        f"{brief['default_cta']}"
    )
    post_fr = (
        f"La plupart des PME à Maurice paient 40 % trop cher sur {topic}.\n\n"
        f"Après 20+ ans en direction IT — et comme créateur d'aiDeven, la première IA 100 % mauricienne — voici la méthode :\n\n"
        f"1. Gardez 100 % la propriété du code, du domaine et du cloud dès le Jour 1.\n"
        f"2. Auditez vos prestataires et la conformité DPA 2017 en 48 heures.\n"
        f"3. Déployez une architecture marque blanche éprouvée en 14 jours.\n\n"
        f"Répondez « AUDIT » ou WhatsApp +230 5816 9420 (fenêtre 09h30–12h30 MUT)."
    )
    evaluation = _grade_post_text(post_en)
    out: dict[str, Any] = {"topic": topic, "platform": platform, "evaluation": evaluation}
    if language in ("en", "both"):
        out["post_en"] = post_en
    if language in ("fr", "both"):
        out["post_fr"] = post_fr
    return out


def repurpose_content(source_text: str, language: str = "both") -> dict[str, Any]:
    """Repurpose any Deal Room, Playbook, or Audit into a 5-day multi-platform content week."""
    snippet = re.sub(r"\s+", " ", source_text).strip()[:280]
    topic = snippet[:70] + ("..." if len(snippet) > 70 else "")
    post = write_and_grade_post(topic=topic, platform="linkedin", language=language)
    return {
        "source_preview": snippet,
        "day_1_linkedin": post.get("post_en", ""),
        "day_2_linkedin_fr": post.get("post_fr", ""),
        "day_3_x_thread": [
            f"1/ Why smart founders are rethinking: {topic}",
            "2/ The hidden trap: 6-month custom builds + vendor lock-in + unbudgeted cloud bills.",
            "3/ The executive move: 48-hour audit -> 14-day white-label deployment -> full IP sovereignty.",
            "4/ Want the 1-page checklist? Reply 'AUDIT'.",
        ],
        "day_4_whatsapp_broadcast": f"Quick executive note: {snippet[:160]} — Happy to share our 14-day blueprint if useful this month.",
        "day_5_short_video_hook": f"Stop spending 6 months on {topic} — here's the 14-day executive shortcut.",
        "post_score": post["evaluation"],
    }


def create_video_storyboard(topic: str, duration_sec: int = 45, language: str = "en") -> dict[str, Any]:
    """Build a 9:16 vertical video storyboard (scenes, captions, voiceover, timing) for phone-size preview."""
    d = max(15, min(int(duration_sec), 90))
    fr = language.lower().startswith("fr")
    scenes = [
        {
            "scene": 1,
            "seconds": f"0–{round(d * 0.15)}s",
            "role": "HOOK",
            "visual": "Direct-to-camera executive close-up, warm studio lighting, bold gold headline overlay",
            "caption": (f"Arrêtez de surpayer pour {topic}" if fr else f"Stop overpaying for {topic}"),
            "voiceover": (f"La plupart des dirigeants perdent 40 % de leur budget IT sur {topic}." if fr else f"Most leaders lose 40 percent of their IT budget on {topic}."),
        },
        {
            "scene": 2,
            "seconds": f"{round(d * 0.15)}–{round(d * 0.45)}s",
            "role": "PROBLEM",
            "visual": "Split screen: bloated 6-month agency quote vs. clean 1-page architecture diagram",
            "caption": ("6 mois d'agence vs 14 jours clé en main" if fr else "6-month agency build vs 14-day turnkey"),
            "voiceover": (f"Les prestataires vendent des mois de code sur mesure alors que l'architecture existe déjà." if fr else f"Agencies sell months of custom code when battle-tested architecture already exists."),
        },
        {
            "scene": 3,
            "seconds": f"{round(d * 0.45)}–{round(d * 0.80)}s",
            "role": "PROOF / FRAMEWORK",
            "visual": "Clean animated checklist: 1. Own Repo  2. 48h Audit  3. 14-Day White-Label",
            "caption": ("1. Propriété 100%  2. Audit 48h  3. Marque Blanche" if fr else "1. Full Ownership  2. 48h Audit  3. White-Label"),
            "voiceover": (f"En 48 heures, nous auditons vos risques et déployons une version marque blanche souveraine en 14 jours." if fr else f"In 48 hours we audit your risks, and deploy a sovereign white-label platform in 14 days."),
        },
        {
            "scene": 4,
            "seconds": f"{round(d * 0.80)}–{d}s",
            "role": "CTA",
            "visual": "Clean executive card with Mauritius / EN-FR badge and WhatsApp QR",
            "caption": ("Écrivez « AUDIT »" if fr else "Comment or DM 'AUDIT'"),
            "voiceover": (f"Écrivez AUDIT pour réserver 15 minutes dans ma fenêtre exécutive." if fr else f"Reply AUDIT to book 15 minutes inside my morning executive window."),
        },
    ]
    full_script = " ".join(s["voiceover"] for s in scenes)
    return {
        "topic": topic,
        "format": "9:16 Vertical Short (1080x1920)",
        "duration_sec": d,
        "language": "fr" if fr else "en",
        "scenes": scenes,
        "full_voiceover": full_script,
    }


TOOLS = {
    "get_or_update_brand_brief": get_or_update_brand_brief,
    "generate_viral_hooks": generate_viral_hooks,
    "write_and_grade_post": write_and_grade_post,
    "repurpose_content": repurpose_content,
    "create_video_storyboard": create_video_storyboard,
}
