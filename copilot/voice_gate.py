"""Shared Deven Voice Gate — wires copilot.deven_mind into all text-generating skills."""

from __future__ import annotations

import re
from typing import Any

from copilot.deven_mind import BANNED_JARGON_PHRASES, audit_deven_alignment

_AI_FILLER_OPENERS: tuple[re.Pattern[str], ...] = (
    re.compile(r"^\s*i hope this (?:message|email|note) finds you well\.?\s*\n+", re.I | re.M),
    re.compile(r"^\s*j['’]esp[èe]re que ce message vous trouve en bonne sant[ée]\.?\s*\n+", re.I | re.M),
    re.compile(r"^\s*(?:certainly!|great question!|i['’]d be happy to help[!.]?)\s*\n*", re.I | re.M),
)

_JARGON_REPLACEMENTS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bsynerg(?:y|ize)\b", re.I), "alignment"),
    (re.compile(r"\bgame[- ]changer\b", re.I), "practical advantage"),
    (re.compile(r"\bthought leadership\b", re.I), "field experience"),
    (re.compile(r"\bholistic ecosystem\b", re.I), "connected system"),
    (re.compile(r"\bleverage paradigm\b", re.I), "practical workflow"),
    (re.compile(r"\blow[- ]hanging fruit\b", re.I), "immediate wins"),
)


def clean_deven_text(text: str) -> str:
    """Strip AI filler openers and corporate jargon while preserving Deven's direct voice."""
    cleaned = (text or "").strip()
    if not cleaned:
        return ""
    for pat in _AI_FILLER_OPENERS:
        cleaned = pat.sub("", cleaned)
    for pat, repl in _JARGON_REPLACEMENTS:
        cleaned = pat.sub(repl, cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned


def apply_deven_voice(text: str, *, context: str = "") -> dict[str, Any]:
    """Normalize text to Deven's No-High-Nose voice and attach honest voice_audit telemetry."""
    cleaned = clean_deven_text(text)
    audit = audit_deven_alignment(cleaned)
    remaining_jargon = [p for p in BANNED_JARGON_PHRASES if p in cleaned.lower()]
    return {
        "text": cleaned,
        "voice_audit": {
            "score": audit.get("score", 0.0),
            "passed": audit.get("passed", False),
            "violations": audit.get("violations", []),
            "remaining_jargon": remaining_jargon,
            "context": context,
        },
    }
