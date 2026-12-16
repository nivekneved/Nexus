with open('skills/rapid_cashflow_hunter/tools.py', 'r', encoding='utf-8') as f:
    c = f.read()

formal_outreach_fn = """def draft_warm_outreach(
    contact_name: str,
    company: str,
    industry: str = "travel_agency",
    offer: str = "48h_audit",
    language: str = "both",
) -> dict[str, Any]:
    \"\"\"Draft a formal, respectful, and unpretentious outreach message (EN/FR).\"\"\"
    raw_name = contact_name.strip()
    parts = raw_name.split()
    last_name = parts[-1] if len(parts) > 1 else raw_name

    if last_name and last_name.lower() not in ("director", "manager", "ceo", "lead"):
        salutation_en = f"Dear Mr./Ms. {last_name}"
        salutation_fr = f"Monsieur/Madame {last_name}"
    else:
        salutation_en = f"Dear Director"
        salutation_fr = f"Monsieur, Madame la Direction"

    ind_label = industry.replace('_', ' ')

    msg_en = (
        f"{salutation_en},\n\n"
        f"I hope this message finds you well.\n\n"
        f"I am reaching out to ask if you might be open to sharing your perspective on a simple technology and process automation workflow I am developing for {ind_label} operators in Mauritius.\n\n"
        f"Given your role at {company}, your feedback would be very valuable to ensure it addresses real operational needs. Would you be open to a brief call or meeting at your convenience?\n\n"
        f"Respectfully,\n"
        f"Karuna Deven Pawaray"
    )

    msg_fr = (
        f"{salutation_fr},\n\n"
        f"J'espère que ce message vous trouve en bonne santé.\n\n"
        f"Je me permets de vous contacter afin de savoir si vous seriez disposé(e) à partager votre avis sur une solution simple d'automatisation et de gestion technologique que je développe pour les entreprises à Maurice.\n\n"
        f"Compte tenu de votre fonction au sein de {company}, vos remarques me seraient d'une grande valeur pour m'assurer qu'elle réponde aux besoins réels du secteur. Auriez-vous la possibilité d'échanger brièvement selon vos disponibilités ?\n\n"
        f"Respectueusement,\n"
        f"Karuna Deven Pawaray"
    )

    res: dict[str, Any] = {"contact": raw_name, "company": company, "offer": offer}
    if language in ("en", "both"):
        res["message_en"] = msg_en
    if language in ("fr", "both"):
        res["message_fr"] = msg_fr
    return res"""

pos1 = c.find('def draft_warm_outreach(')
if pos1 != -1:
    pos2 = c.find('def package_48h_it_audit(', pos1)
    if pos2 != -1:
        c = c[:pos1] + formal_outreach_fn + "\n\n\n" + c[pos2:]

with open('skills/rapid_cashflow_hunter/tools.py', 'w', encoding='utf-8') as f:
    f.write(c)

print("Updated draft_warm_outreach with formal, respectful tone successfully!")
