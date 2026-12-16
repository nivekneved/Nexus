import re

with open('skills/target_intelligence/tools.py', 'r', encoding='utf-8') as f:
    c = f.read()

# Enhance _search_public_domain_emails to search both domain and company name on public web
upgraded_search_fn = """def _search_public_domain_emails(domain: str, company_name: str = "") -> tuple[list[str], list[str], list[str]]:
    \"\"\"Public web search for @domain emails, phone numbers, and executive names across public web indices.\"\"\"
    found_emails: list[str] = []
    found_phones: list[str] = []
    found_names: list[str] = []

    if not domain and not company_name:
        return [], [], []

    q_terms = []
    if domain:
        q_terms.append(f'"@{domain}"')
    if company_name:
        q_terms.append(f'"{company_name}" email OR phone OR director')

    query_str = " ".join(q_terms)
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) aiDeven-Research/1.0"}
        with httpx.Client(timeout=7.0, follow_redirects=True, headers=headers) as client:
            r = client.get("https://html.duckduckgo.com/html/", params={"q": query_str})
            if r.status_code == 200:
                text = r.text

                # Extract emails
                for em in EMAIL_RE.findall(text):
                    em_l = em.lower()
                    if (not domain or em_l.endswith(f"@{domain}")) and em_l not in found_emails:
                        found_emails.append(em_l)

                # Extract Mauritian phone numbers
                for ph in MU_PHONE_RE.findall(text):
                    ph_clean = ph.strip()
                    if ph_clean not in found_phones:
                        found_phones.append(ph_clean)

                # Extract executive names
                plain = re.sub(r"<[^>]+>", " ", text)
                for m in EXEC_NAME_RE.finditer(plain):
                    nm = m.group(1).strip()
                    if nm and nm not in found_names:
                        found_names.append(nm)
    except Exception:
        pass
    return found_emails, found_phones, found_names"""

pos1 = c.find('def _search_public_domain_emails')
if pos1 != -1:
    pos2 = c.find('def _generate_exec_patterns', pos1)
    if pos2 != -1:
        c = c[:pos1] + upgraded_search_fn + "\n\n\n" + c[pos2:]

# Update lock_on_target to call the upgraded web search
c = c.replace(
    'for pub_em in _search_public_domain_emails(clean_domain):',
    'pub_ems, pub_phs, pub_nms = _search_public_domain_emails(clean_domain, comp)\n        for pub_ph in pub_phs:\n            if pub_ph not in phones: phones.append(pub_ph)\n        for pub_em in pub_ems:'
)

with open('skills/target_intelligence/tools.py', 'w', encoding='utf-8') as f:
    f.write(c)

print("Upgraded deep web OSINT search in skills/target_intelligence/tools.py successfully!")
