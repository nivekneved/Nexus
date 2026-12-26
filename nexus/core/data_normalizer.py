"""Canonical data normalizers for aiDeven (Mauritius CRM & OSINT).

Zero-regression, zero-fabrication helpers:
  - normalize_company_name(): preserves real registered brackets like (Mauritius) or acronyms,
    extracts contact names in brackets, strips scraper noise like (former ...).
  - normalize_phones(): strips letters/noise and formats Mauritius numbers as +230 XXXXXXX / XXXXXXXX.
  - normalize_mu_district(): maps messy city/district strings to canonical Mauritius locations.
"""

from __future__ import annotations

import re

_KEEP_BRACKET_RE = re.compile(
    r"^(?:mauritius|maurice|mtius|indian\s+ocean|rodrigues|mu|[A-Z0-9&.\-]{2,10})$",
    re.I,
)
_NOISE_BRACKET_RE = re.compile(
    r"\((?:former\b[^)]*|ex[\s\-][^)]*|now\b[^)]*|formerly\b[^)]*)\)|\[\s*\]|\(\s*\)",
    re.I,
)
_CONTACT_BRACKET_RE = re.compile(
    r"\(((?:Mr|Mrs|Ms|Dr|Prof|M\.|Mme)\b[^)]+|[^)]*&[^)]+)\)",
    re.I,
)

_TOWN_TO_CANONICAL: list[tuple[str, str]] = [
    ("port louis", "Port Louis"),
    ("mer rouge", "Port Louis"),
    ("roche bois", "Port Louis"),
    ("bell village", "Port Louis"),
    ("caudan", "Port Louis"),
    ("pailles", "Pailles, Port Louis"),
    ("ebene", "Ebène, Plaines Wilhems"),
    ("ébène", "Ebène, Plaines Wilhems"),
    ("quatre bornes", "Quatre Bornes, Plaines Wilhems"),
    ("quatre-bornes", "Quatre Bornes, Plaines Wilhems"),
    ("rose hill", "Rose Hill, Plaines Wilhems"),
    ("rose-hill", "Rose Hill, Plaines Wilhems"),
    ("beau bassin", "Beau Bassin, Plaines Wilhems"),
    ("beau-bassin", "Beau Bassin, Plaines Wilhems"),
    ("curepipe", "Curepipe, Plaines Wilhems"),
    ("floreal", "Floréal, Plaines Wilhems"),
    ("floréal", "Floréal, Plaines Wilhems"),
    ("forest side", "Forest Side, Plaines Wilhems"),
    ("vacoas", "Vacoas-Phoenix, Plaines Wilhems"),
    ("phoenix", "Vacoas-Phoenix, Plaines Wilhems"),
    ("candos", "Candos, Plaines Wilhems"),
    ("palma", "Palma, Plaines Wilhems"),
    ("highlands", "Highlands, Plaines Wilhems"),
    ("midlands", "Midlands, Plaines Wilhems"),
    ("la marie", "La Marie, Plaines Wilhems"),
    ("coromandel", "Coromandel, Plaines Wilhems"),
    ("plaines wilhems", "Plaines Wilhems"),
    ("grand baie", "Grand Baie, Rivière du Rempart"),
    ("grand bay", "Grand Baie, Rivière du Rempart"),
    ("pereybere", "Péreybère, Rivière du Rempart"),
    ("péreybère", "Péreybère, Rivière du Rempart"),
    ("cap malheureux", "Cap Malheureux, Rivière du Rempart"),
    ("goodlands", "Goodlands, Rivière du Rempart"),
    ("grand gaube", "Grand Gaube, Rivière du Rempart"),
    ("calodyne", "Calodyne, Rivière du Rempart"),
    ("petit raffray", "Petit Raffray, Rivière du Rempart"),
    ("mapou", "Mapou, Rivière du Rempart"),
    ("riviere du rempart", "Rivière du Rempart"),
    ("rivière du rempart", "Rivière du Rempart"),
    ("trou aux biches", "Trou aux Biches, Pamplemousses"),
    ("triolet", "Triolet, Pamplemousses"),
    ("terre rouge", "Terre Rouge, Pamplemousses"),
    ("terre-rouge", "Terre Rouge, Pamplemousses"),
    ("pointe aux canonniers", "Pointe aux Canonniers, Pamplemousses"),
    ("pointe aux piments", "Pointe aux Piments, Pamplemousses"),
    ("long mountain", "Long Mountain, Pamplemousses"),
    ("morcellement st andre", "Morcellement St André, Pamplemousses"),
    ("plaine des papayes", "Plaine des Papayes, Pamplemousses"),
    ("calebasses", "Calebasses, Pamplemousses"),
    ("pamplemousses", "Pamplemousses"),
    ("st pierre", "Saint-Pierre, Moka"),
    ("saint pierre", "Saint-Pierre, Moka"),
    ("saint-pierre", "Saint-Pierre, Moka"),
    ("bagatelle", "Bagatelle, Moka"),
    ("reduit", "Réduit, Moka"),
    ("réduit", "Réduit, Moka"),
    ("dagotiere", "Dagotière, Moka"),
    ("dagotière", "Dagotière, Moka"),
    ("montagne blanche", "Montagne Blanche, Moka"),
    ("quartier militaire", "Quartier Militaire, Moka"),
    ("moka", "Moka"),
    ("central flacq", "Central Flacq, Flacq"),
    ("trou d'eau douce", "Trou d'Eau Douce, Flacq"),
    ("bel air", "Bel Air Rivière Sèche, Flacq"),
    ("lallmatie", "Lallmatie, Flacq"),
    ("poste de flacq", "Poste de Flacq, Flacq"),
    ("quatre cocos", "Quatre Cocos, Flacq"),
    ("bon accueil", "Bon Accueil, Flacq"),
    ("brisee verdiere", "Brisée Verdière, Flacq"),
    ("flacq", "Flacq"),
    ("l'escalier", "L'Escalier, Grand Port"),
    ("mahebourg", "Mahébourg, Grand Port"),
    ("mahébourg", "Mahébourg, Grand Port"),
    ("plaine magnien", "Plaine Magnien, Grand Port"),
    ("ssr airport", "SSR Airport, Grand Port"),
    ("plaisance", "Plaisance, Grand Port"),
    ("blue bay", "Blue Bay, Grand Port"),
    ("new grove", "New Grove, Grand Port"),
    ("rose belle", "Rose Belle, Grand Port"),
    ("bananes", "Bananes, Grand Port"),
    ("grand port", "Grand Port"),
    ("chemin grenier", "Chemin Grenier, Savanne"),
    ("souillac", "Souillac, Savanne"),
    ("chamouny", "Chamouny, Savanne"),
    ("savanne", "Savanne"),
    ("flic en flac", "Flic en Flac, Black River"),
    ("tamarin", "Tamarin, Black River"),
    ("albion", "Albion, Black River"),
    ("bambous", "Bambous, Black River"),
    ("black river", "Black River"),
    ("riviere noire", "Black River"),
    ("rivière noire", "Black River"),
    ("port mathurin", "Port Mathurin, Rodrigues"),
    ("rodrigues", "Rodrigues"),
]


def normalize_company_name(name: str) -> tuple[str, str]:
    """Return (clean_name, extracted_contact_or_empty)."""
    s = re.sub(r"\s+", " ", (name or "").strip())
    if not s:
        return "", ""

    extracted_contact = ""
    m_c = _CONTACT_BRACKET_RE.search(s)
    if m_c:
        extracted_contact = m_c.group(1).strip()
        s = (s[: m_c.start()] + " " + s[m_c.end() :]).strip()

    s = _NOISE_BRACKET_RE.sub("", s)
    s = re.sub(r"\s+", " ", s).strip(" ,;-")
    return s, extracted_contact


def normalize_phones(phones_str: str) -> str:
    """Normalize phone list: strip letters/junk and format Mauritius numbers as +230 XXXXXXX/XXXXXXXX."""
    if not phones_str or not phones_str.strip():
        return ""
    cleaned: list[str] = []
    seen: set[str] = set()
    for part in re.split(r"[,;/|]+", phones_str):
        digits = re.sub(r"\D", "", part)
        if not digits:
            continue
        if digits.startswith("00230"):
            digits = digits[5:]
        elif digits.startswith("230") and len(digits) >= 10:
            digits = digits[3:]
        if len(digits) in (7, 8) and digits not in ("0000000", "00000000"):
            fmt = f"+230 {digits}"
        elif 9 <= len(digits) <= 15:
            fmt = f"+{digits}"
        else:
            continue
        if fmt not in seen:
            seen.add(fmt)
            cleaned.append(fmt)
    return ", ".join(cleaned)


def normalize_mu_district(district_str: str) -> str:
    """Normalize Mauritius city/district strings to canonical clean values."""
    raw = re.sub(r"\s+", " ", (district_str or "").strip())
    if not raw or raw.lower() in ("unknown", "n/a", "na", "none", "-", "—", "mauritius", "maurice"):
        return "Mauritius"

    # Strip trailing ' District' and inspect primary token before '/'
    primary = raw.split("/")[0].strip()
    primary_low = re.sub(r"\bdistrict\b", "", primary, flags=re.I).strip(" ,").lower()

    for key, canonical in _TOWN_TO_CANONICAL:
        if key in primary_low:
            return canonical

    # Fallback: strip redundant 'X, X' and 'District'
    cleaned = re.sub(r"\s+district\b", "", primary, flags=re.I).strip(" ,")
    if "," in cleaned:
        a, b = [x.strip() for x in cleaned.split(",", 1)]
        if a.lower() == b.lower():
            return a
    return cleaned or "Mauritius"
