"""
Trilingual Localization & i18n Engine for aiDeven.
Supports English, Français, and Kreol Morisien.
"""
from typing import Any, Dict

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "en": {
        "app_name": "aiDeven Command Center",
        "greeting": "Good morning, Deven",
        "subtitle": "Autonomous Sovereign Executive Command Center",
        "stage_1": "1. Morning Brief",
        "stage_2": "2. Client Status (Intake Hub)",
        "stage_3": "3. Target Intelligence (OSINT)",
        "stage_4": "4. Client Detail Sheet",
        "stage_5": "5. Value Pitch & Proposals",
        "stage_6": "6. Advisory & Contracts",
        "stage_7": "7. Quant & Risk Stewardship",
        "stage_8": "8. Job Applications",
        "stage_9": "9. Skills & Task Launcher",
        "verified_revenue": "Verified Revenue",
        "active_tasks": "Active Tasks",
        "system_status": "System Status: Online 24/7",
        "kill_switch": "KILL ALL",
        "override_active": "Creator Override Active",
    },
    "fr": {
        "app_name": "Centre de Commandement aiDeven",
        "greeting": "Bonjour, Deven",
        "subtitle": "Centre de Commandement Exécutif Souverain Autonome",
        "stage_1": "1. Brief du Matin",
        "stage_2": "2. Statut Client (Centre d'Intégration)",
        "stage_3": "3. Intelligence Cible (OSINT)",
        "stage_4": "4. Fiche Détaillée Client",
        "stage_5": "5. Propositions de Valeur",
        "stage_6": "6. Conseils & Contrats",
        "stage_7": "7. Gestion des Risques & Quants",
        "stage_8": "8. Candidatures",
        "stage_9": "9. Bibliothèques de Compétences",
        "verified_revenue": "Revenu Vérifié",
        "active_tasks": "Tâches Actives",
        "system_status": "Statut Système : En ligne 24h/24",
        "kill_switch": "ARRÊT D'URGENCE",
        "override_active": "Mode Créateur Actif",
    },
    "km": {
        "app_name": "Sant Komann aiDeven",
        "greeting": "Bonzour, Deven",
        "subtitle": "Sant Komann Ekzekitif Ottonom Maurice",
        "stage_1": "1. Briefing Dimaten",
        "stage_2": "2. Statut Kliyan (Hub Ingestion)",
        "stage_3": "3. Rehers OSINT lor Cible",
        "stage_4": "4. Fisi Detay Kliyan",
        "stage_5": "5. Proposision Valer & Offre",
        "stage_6": "6. Kontra & Advisory",
        "stage_7": "7. Gestion Risk & Quant",
        "stage_8": "8. Aplikasi Travay",
        "stage_9": "9. Lanser Konpetans (Skills)",
        "verified_revenue": "Revenu Verifie",
        "active_tasks": "Travay Aktif",
        "system_status": "Statut Sistèm: En linj 24h/24",
        "kill_switch": "ARETE TOU",
        "override_active": "Mode Kreator Aktif",
    },
}

def get_translations(lang: str = "en") -> Dict[str, str]:
    """Retrieve full UI translation dictionary for a given language code (en, fr, km)."""
    clean_lang = lang.lower().strip()
    if clean_lang not in TRANSLATIONS:
        clean_lang = "en"
    return TRANSLATIONS[clean_lang]

def translate_key(key: str, lang: str = "en") -> str:
    """Retrieve localized string for a specific key."""
    dictionary = get_translations(lang)
    return dictionary.get(key, TRANSLATIONS["en"].get(key, key))
