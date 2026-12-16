import re

# 1. Update skills/content_monetizer/tools.py
with open('skills/content_monetizer/tools.py', 'r', encoding='utf-8') as f:
    cm = f.read()

vsl_update = '''def write_b2b_vsl_script(
    topic: str,
    offer_cta: str = "Request a 1-Page Framework Review",
    duration_sec: int = 60,
    language: str = "both",
) -> dict[str, Any]:
    """Write a formal, respectful, and unpretentious B2B Video Sales Letter script focusing on clarity and cost predictability."""
    d = max(30, min(int(duration_sec), 90))
    en = f"""# B2B Video Presentation ({d}s) — {topic}
**Target Audience:** Executive Directors, SME Founders, Operations Leaders

- **0–10s [RESPECTFUL CONTEXT]:** "Managing complex IT infrastructure, vendor quotes, and cloud costs can create unexpected operational friction for growing organizations in Mauritius."
- **10–30s [THE SOCRATIC QUESTION]:** "When reviewing software processes, many leadership teams ask: 'How can we gain complete clarity over our stack without getting locked into rigid vendor contracts?'"
- **30–50s [THE SIMPLE FRAMEWORK]:** "We work alongside local teams to deliver clean 14-day turnkey setups and flat-fee risk audits—giving you total ownership of your source code and data sovereignty from Day 1."
- **50–{d}s [COURTEOUS INVITATION]:** "{offer_cta}. We would be glad to share our simple framework at your convenience."
"""
    fr = f"""# Présentation B2B ({d}s) — {topic}
**Cible :** Directeurs Généraux, Fondateurs PME, Responsables des Opérations

- **0–10s [CONTEXTE RESPECTUEUX] :** « La gestion des infrastructures informatiques et des devis prestataires peut générer de l'incertitude pour les entreprises à Maurice. »
- **10–30s [LA QUESTION SOCRATIQUE] :** « Lors de la révision des systèmes, beaucoup de dirigeants se demandent : 'Comment obtenir une clarté totale sur notre architecture sans s'enfermer dans des contrats rigides ?' »
- **30–50s [LA SOLUTION SIMPLE] :** « Nous accompagnons les équipes dirigeantes avec des déploiements clés en main sous 14 jours et des audits à tarif fixe—vous garantissant la pleine propriété de votre code et de vos données. »
- **50–{d}s [INVITATION COURTOISE] :** « {offer_cta}. Nous serions honorés de vous présenter ce cadre d'analyse selon vos disponibilités. »
"""
    out: dict[str, Any] = {"topic": topic, "duration_sec": d, "cta": offer_cta}
    if language in ("en", "both"):
        out["script_en"] = en
    if language in ("fr", "both"):
        out["script_fr"] = fr
    return out'''

pos1 = cm.find('def write_b2b_vsl_script(')
pos2 = cm.find('def render_local_video(', pos1)
if pos1 != -1 and pos2 != -1:
    cm = cm[:pos1] + vsl_update + "\n\n\n" + cm[pos2:]

with open('skills/content_monetizer/tools.py', 'w', encoding='utf-8') as f:
    f.write(cm)

print("Updated content_monetizer VSL scripts to formal, respectful, Socratic tone!")

# 2. Update skills/digital_ip_monetizer/tools.py
with open('skills/digital_ip_monetizer/tools.py', 'r', encoding='utf-8') as f:
    dim = f.read()

dim = dim.replace(
    'f"# MASTER SERVICES AGREEMENT (MSA)\\n\\n"',
    'f"# MASTER SERVICES AGREEMENT (MSA)\\n\\n*Conformed under the Laws of the Republic of Mauritius & Data Protection Act 2017*\\n\\n"'
)

with open('skills/digital_ip_monetizer/tools.py', 'w', encoding='utf-8') as f:
    f.write(dim)

print("Updated digital_ip_monetizer legal contracts successfully!")
