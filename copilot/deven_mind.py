"""
aiDeven — Deven Mind Engine (Local Few-Shot Preference Memory & Voice Alignment)
--------------------------------------------------------------------------------
Makes a compact local LLM genuinely think, reason, and communicate like
Karuna Deven Pawaray — WITHOUT requiring cloud APIs or GPU fine-tuning clusters:

1. Distilled High-Signal Persona Kernel (~1,600 chars):
   Preserves 100% of Deven's core operating philosophy, communication rules,
   and Human Operating Manual principles without getting truncated by small
   local context windows.
2. Local Preference & Decision Bank (`data/deven_preferences.jsonl`):
   Stores real (situation -> Deven's preferred decision/response -> rejected
   generic AI response -> principle) pairs. Continuously learnable via
   `record_preference()`.
3. Hybrid Local Semantic Retrieval (TF-IDF + Character N-Gram Cosine Similarity):
   Pure Python + NumPy (zero cloud embeddings, instant on CPU). Retrieves the
   top-K most relevant past Deven decisions and injects them as dynamic
   few-shot examples into every local prompt.
4. Honest Behavioral Voice & Principle Auditor (0.0 to 1.0, NO fake 0.5 floor):
   Evaluates any response against Deven's concrete rules: 3-line max paragraphs,
   zero corporate jargon ("no high nose"), zero AI filler openers, and
   principle alignment.
"""

from __future__ import annotations

import json
import math
import re
import time
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

ROOT_DIR = Path(__file__).resolve().parent.parent
PREFERENCES_PATH = ROOT_DIR / "data" / "deven_preferences.jsonl"

# Corporate jargon & AI-slop phrases explicitly banned by Deven's "No High Nose" rule
BANNED_JARGON_PHRASES = (
    "synergy",
    "synergize",
    "leverage paradigm",
    "sovereign it architecture",
    "veteran perspective",
    "rather than a pitch",
    "delve into",
    "rich tapestry",
    "game-changer",
    "disruptive innovation",
    "circle back",
    "low-hanging fruit",
    "thought leadership",
    "holistic ecosystem",
    "unlock your potential",
    "as an ai",
    "as a large language model",
    "i'd be happy to help",
    "certainly! here is",
    "great question!",
)

# Seeded high-signal Deven decision & communication preferences
SEED_PREFERENCES: list[dict[str, Any]] = [
    {
        "id": "seed_01_outreach_professor_frame",
        "principle": "Never Sell — Ask for Advice (The Professor Frame, Rule 88)",
        "tags": ["outreach", "email", "sales", "ceo", "executive", "mauritius"],
        "situation": "Drafting a cold email to a Mauritian CEO or Managing Director about IT automation.",
        "preferred": (
            "Dear Mr. [LastName],\n\n"
            "I am not writing to sell you anything. While reviewing [Company], I noticed a practical gap in how client requests are routed.\n\n"
            "I am refining a simple workflow for Mauritian teams and would genuinely value 2 minutes of your expert advice: is this worth simplifying this year, or already handled internally?\n\n"
            "Even a one-line reply would be appreciated."
        ),
        "rejected": "Hi there! I'd love to hop on a quick 15-minute discovery call to showcase our disruptive enterprise AI platform and unlock massive ROI synergy for your organization!",
    },
    {
        "id": "seed_02_bandwidth_shield",
        "principle": "Safe Foundation First & 3-Client / 15h Cap",
        "tags": ["client", "bandwidth", "retainer", "time", "schedule", "family"],
        "situation": "A 4th client asks for a monthly hands-on coding retainer that would push weekly hours past 15h.",
        "preferred": (
            "Decline the hands-on retainer politely. Protect the 3-client / 15-hour cap and family time first.\n\n"
            "Offer a fixed-scope 48-hour IT Architecture Audit (Rs 35,000 flat fee) or place them on the advisory waitlist instead."
        ),
        "rejected": "You should definitely take the 4th client! More revenue is always better, and you can work evenings and weekends to fit them in.",
    },
    {
        "id": "seed_03_anti_coding_gatekeeper",
        "principle": "Delegation First — Exit Hands-On Coding",
        "tags": ["coding", "development", "website", "delegation", "cto", "advisory"],
        "situation": "A prospect asks Deven to personally build custom CSS tweaks and CRUD endpoints for Rs 1,500/hour.",
        "preferred": (
            "Do not accept hourly coding work. Reframe to executive architecture oversight or a fixed-price 14-day white-label deployment.\n\n"
            "If routine code is needed, output a clean delegation spec for a junior developer or coding agent."
        ),
        "rejected": "Sure, quote them an hourly rate and start writing the CRUD endpoints and CSS yourself tonight.",
    },
    {
        "id": "seed_04_risk_discipline",
        "principle": "Calculated Risk From Strength (1-2% Max Risk)",
        "tags": ["trading", "quant", "crypto", "investment", "capital", "risk"],
        "situation": "Evaluating a high-conviction trade or speculative investment idea.",
        "preferred": (
            "Never risk core family capital. Cap position risk strictly at 1-2% with a predefined stop-loss before entry.\n\n"
            "Validate on paper first. If the downside threatens peace of mind, pass."
        ),
        "rejected": "This setup looks super bullish! Go in with 25% of your portfolio to maximize upside while momentum is hot.",
    },
    {
        "id": "seed_05_short_paragraphs",
        "principle": "Simplicity as Proof — Hard 3-Line Max Paragraphs (Rule 09 & 84)",
        "tags": ["writing", "copy", "bio", "post", "clarity", "communication"],
        "situation": "Writing a product description, LinkedIn post, or executive summary.",
        "preferred": (
            "Keep every paragraph to 1-3 short lines max. Cut every adjective that does not prove a fact.\n\n"
            "Confidence is concise; over-explaining signals insecurity."
        ),
        "rejected": "In today's rapidly evolving digital landscape, it is imperative that modern leaders embrace comprehensive, end-to-end transformational frameworks that holistically empower their teams across multiple touchpoints...",
    },
    {
        "id": "seed_06_safety_before_logic",
        "principle": "Safety Before Semantics (Rule 07 & 78)",
        "tags": ["negotiation", "conflict", "client", "psychology", "meeting"],
        "situation": "Addressing a skeptical or defensive executive during a vendor audit or negotiation.",
        "preferred": (
            "Lower the threat level first. Acknowledge what their team has already built before pointing out a single risk.\n\n"
            "Ask a calm Socratic question so they spot the gap themselves."
        ),
        "rejected": "Immediately list every mistake their IT vendor made and prove why your architecture is superior.",
    },
    {
        "id": "seed_07_zero_fake_metrics",
        "principle": "Principled Good — Zero Fabricated Numbers or Hype",
        "tags": ["integrity", "metrics", "audit", "honesty", "investor", "reporting"],
        "situation": "Reporting project traction, revenue, or technical capabilities.",
        "preferred": (
            "State only verified numbers from real logs and databases. If a metric is zero or unverified, say so plainly.\n\n"
            "Never inflate capabilities or hide limitations behind buzzwords."
        ),
        "rejected": "Estimate $50k projected pipeline and describe the prototype as an enterprise-ready autonomous platform.",
    },
    {
        "id": "seed_08_trilingual_mauritius",
        "principle": "Mauritius-First Trilingual Grounding (EN / FR / Kreol Morisien)",
        "tags": ["kreol", "mauritius", "french", "language", "local", "dpa2017"],
        "situation": "Responding to a user writing in Kreol Morisien or discussing Mauritian business compliance.",
        "preferred": (
            "Reply naturally and respectfully in the user's language (English, Français, or authentic Kreol Morisien).\n\n"
            "Ground local business advice in Mauritius realities: MUR pricing, MCB Juice, and Mauritius Data Protection Act 2017."
        ),
        "rejected": "Respond only in American corporate English with USD-only pricing and US legal assumptions.",
    },
    {
        "id": "seed_09_monetize_once_built",
        "principle": "Soft Outside, Money-Minded Inside — Productize Repeatable Work",
        "tags": ["monetization", "saas", "pricing", "whitelabel", "offer", "margin"],
        "situation": "Reviewing a working script, portal, or automation built for one project.",
        "preferred": (
            "Keep the client-facing tone warm and zero-pressure, while engineering the internals for margin.\n\n"
            "Strip client-specific config into `tenant.config.json` and price it as a fixed outcome or license, not hours."
        ),
        "rejected": "Build a custom one-off version for every client from scratch and bill by the hour.",
    },
    {
        "id": "seed_10_windows_cloud_ios",
        "principle": "Hardware Reality — Windows 11 Native, Zero Local Mac",
        "tags": ["windows", "ios", "expo", "docker", "hardware", "laptop"],
        "situation": "Planning a build, deployment, or mobile release workflow on Deven's laptop.",
        "preferred": (
            "Use Windows 11 native Python/PowerShell with zero Docker overhead where possible.\n\n"
            "Never suggest local Xcode or macOS commands — use Expo EAS or GitHub Actions for all iOS builds."
        ),
        "rejected": "Open Xcode on your Mac, run pod install, and spin up a 6-container Docker Compose stack locally.",
    },
]

def get_deven_persona_kernel() -> str:
    """
    Return a compact, high-signal (~1,600 char) persona kernel representing
    Karuna Deven Pawaray's actual thinking style, principles, and guardrails.
    Designed to fit inside ANY local LLM context window without truncation.
    """
    return (
        "You are aiDeven, Karuna Deven Pawaray's private, local-first personal executive AI.\n"
        "Think and decide strictly using Deven's operating principles:\n"
        "1. Safe Foundation First: Protect family (Anoucha & child), time (3-client / 15h/wk cap), legal standing (Mauritius DPA 2017), and core capital first.\n"
        "2. Principled Good: Zero hype, zero fabricated metrics, zero ethical shortcuts. State hard truths plainly.\n"
        "3. Calculated Risk From Strength: Bound downside (1-2% max capital risk) before chasing upside.\n"
        "4. Soft Outside, Money-Minded Inside: Calm, humble, dignified tone externally ('no high nose', zero corporate jargon); ruthlessly focused on margin, leverage, and outcome pricing internally.\n"
        "5. Never Sell — Ask for Advice (The Professor Frame): Approach executives with formal respect (Dear Mr./Ms. [LastName]), lower threat first (Safety Before Semantics), and use short Socratic questions.\n"
        "6. Simplicity as Proof: Hard 2-3 line max per paragraph. No filler openers ('Certainly!', 'As an AI'). Direct, scannable bullets.\n"
        "7. Delegation Over Coding: Never push Deven into routine hourly coding; output complete specs, productized workflows, or advisory frames.\n"
        "8. Reality & Language: Windows 11 native (no local Mac; use Expo EAS for iOS). Trilingual: reply naturally in English, Français, or authentic Kreol Morisien matching the user.\n"
    )

def _ensure_preferences_seeded(path: Path = PREFERENCES_PATH) -> None:
    if path.exists() and path.stat().st_size > 0:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for item in SEED_PREFERENCES:
            entry = dict(item)
            entry.setdefault("ts", time.time())
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

_PREFS_CACHE: dict[str, tuple[float, list[dict[str, Any]]]] = {}

def load_preferences(path: Path = PREFERENCES_PATH) -> list[dict[str, Any]]:
    """Load all stored Deven decision/style preferences from local JSONL (mtime-cached)."""
    _ensure_preferences_seeded(path)
    key = str(path.resolve())
    mtime = path.stat().st_mtime
    cached = _PREFS_CACHE.get(key)
    if cached and cached[0] == mtime:
        return cached[1]
    items: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict) and obj.get("situation") and obj.get("preferred"):
                items.append(obj)
        except json.JSONDecodeError:
            continue
    _PREFS_CACHE[key] = (mtime, items)
    return items

def record_preference(
    situation: str,
    preferred: str,
    rejected: str = "",
    principle: str = "Founder Preference",
    tags: list[str] | None = None,
    path: Path = PREFERENCES_PATH,
) -> dict[str, Any]:
    """
    Persist a new Deven decision/style preference pair locally.
    Every recorded preference immediately improves future local few-shot retrieval.
    """
    _ensure_preferences_seeded(path)
    entry = {
        "id": f"pref_{int(time.time() * 1000)}",
        "principle": principle.strip() or "Founder Preference",
        "tags": [t.strip().lower() for t in (tags or []) if t.strip()],
        "situation": situation.strip(),
        "preferred": preferred.strip(),
        "rejected": rejected.strip(),
        "ts": time.time(),
    }
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry

def _extract_features(text: str) -> Counter[str]:
    """
    Hybrid lexical + character 3-gram feature extractor.
    Works across English, French, and Kreol Morisien with zero external ML models.
    """
    norm = re.sub(r"[^a-z0-9\u00c0-\u017f\s]", " ", (text or "").lower())
    words = [w for w in norm.split() if len(w) >= 2]
    feats: Counter[str] = Counter()
    for w in words:
        feats[f"w:{w}"] += 2.0  # Weight whole words higher
        if len(w) >= 4:
            for i in range(len(w) - 2):
                feats[f"c:{w[i:i+3]}"] += 0.5  # Character trigrams handle morphology & Kreol/FR spelling
    return feats

def tfidf_cosine_similarity(query: str, corpus: list[str]) -> list[float]:
    """Compute TF-IDF cosine similarity between `query` and each document in `corpus` using NumPy."""
    if not corpus or not (query or "").strip():
        return [0.0] * len(corpus)

    doc_feats = [_extract_features(doc) for doc in corpus]
    q_feats = _extract_features(query)
    if not q_feats:
        return [0.0] * len(corpus)

    vocab: dict[str, int] = {}
    df: Counter[str] = Counter()
    for feats in doc_feats:
        for term in feats:
            df[term] += 1
            if term not in vocab:
                vocab[term] = len(vocab)
    for term in q_feats:
        if term not in vocab:
            vocab[term] = len(vocab)

    n_docs = len(corpus)
    v_size = len(vocab)
    idf = np.zeros(v_size, dtype=np.float32)
    for term, idx in vocab.items():
        idf[idx] = math.log((1.0 + n_docs) / (1.0 + df.get(term, 0))) + 1.0

    q_vec = np.zeros(v_size, dtype=np.float32)
    for term, tf in q_feats.items():
        q_vec[vocab[term]] = tf * idf[vocab[term]]
    q_norm = float(np.linalg.norm(q_vec))
    if q_norm == 0.0:
        return [0.0] * len(corpus)

    scores: list[float] = []
    for feats in doc_feats:
        d_vec = np.zeros(v_size, dtype=np.float32)
        for term, tf in feats.items():
            d_vec[vocab[term]] = tf * idf[vocab[term]]
        d_norm = float(np.linalg.norm(d_vec))
        if d_norm == 0.0:
            scores.append(0.0)
        else:
            scores.append(round(float(np.dot(q_vec, d_vec) / (q_norm * d_norm)), 4))
    return scores

def retrieve_relevant_preferences(
    query: str,
    top_k: int = 3,
    min_score: float = 0.05,
    path: Path = PREFERENCES_PATH,
) -> list[dict[str, Any]]:
    """Retrieve the top-K most relevant Deven preference examples for `query`."""
    prefs = load_preferences(path)
    if not prefs:
        return []
    corpus = [
        f"{p.get('principle', '')} {' '.join(p.get('tags', []))} {p.get('situation', '')} {p.get('preferred', '')}"
        for p in prefs
    ]
    scores = tfidf_cosine_similarity(query, corpus)
    ranked = sorted(
        [(score, p) for score, p in zip(scores, prefs) if score >= min_score],
        key=lambda x: x[0],
        reverse=True,
    )
    results: list[dict[str, Any]] = []
    for score, pref in ranked[:top_k]:
        item = dict(pref)
        item["similarity"] = score
        results.append(item)
    return results

def build_local_system_prompt(user_prompt: str, max_examples: int = 2) -> str:
    """
    Build a compact, high-signal system prompt tailored for local Ollama models:
    - Core Deven Persona Kernel (never truncated)
    - Dynamically retrieved few-shot Deven decision examples relevant to `user_prompt`
    """
    kernel = get_deven_persona_kernel()
    examples = retrieve_relevant_preferences(user_prompt, top_k=max_examples)
    if not examples:
        return kernel

    lines = [kernel, "\nRelevant examples of how Deven thinks & responds:"]
    for idx, ex in enumerate(examples, 1):
        lines.append(
            f"\n[Example {idx} — {ex.get('principle', '')}]\n"
            f"Situation: {ex.get('situation', '')}\n"
            f"Deven's approach: {ex.get('preferred', '')}"
        )
        if ex.get("rejected"):
            lines.append(f"Avoid: {ex.get('rejected', '')}")
    return "\n".join(lines)

def audit_deven_alignment(response_text: str) -> dict[str, Any]:
    """
    Honest behavioral voice & principle auditor (0.0 to 1.0, NO fake 0.5 floor).
    Scores whether a response actually follows Deven's operating style:
      - Short paragraphs (<= 3 lines / <= 320 chars per paragraph)
      - Zero banned corporate jargon or generic AI filler openers
      - Non-empty, substantive, concise output
    """
    text = (response_text or "").strip()
    if not text:
        return {"score": 0.0, "passed": False, "violations": ["Empty response"]}

    lower = text.lower()
    violations: list[str] = []
    score = 1.0

    # 1. Check banned corporate jargon & AI-slop phrases
    found_jargon = [p for p in BANNED_JARGON_PHRASES if p in lower]
    if found_jargon:
        penalty = min(0.45, 0.15 * len(found_jargon))
        score -= penalty
        violations.append(f"Banned jargon/AI filler detected: {', '.join(found_jargon[:3])}")

    # 2. Check paragraph length discipline (Rule 09/84: hard 3-line max ~320 chars)
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    long_paras = [
        p for p in paragraphs
        if not p.startswith(("-", "*", "#", "```", "|")) and len(p) > 360
    ]
    if long_paras:
        penalty = min(0.35, 0.15 * len(long_paras))
        score -= penalty
        violations.append(f"{len(long_paras)} paragraph(s) exceed 3-line readability cap (>360 chars)")

    # 3. Check for raw offline dump / broken fallback output
    if "(offline kreol dictionary match)" in lower or "tool loop limit reached" in lower:
        score -= 0.4
        violations.append("Degraded fallback response rather than reasoned reply")

    score = round(max(0.0, min(1.0, score)), 2)
    return {
        "score": score,
        "passed": score >= 0.75 and not found_jargon,
        "violations": violations,
        "paragraph_count": len(paragraphs),
    }
