with open('skills/target_intelligence/tools.py', 'r', encoding='utf-8') as f:
    c = f.read()

fallback_logic = """    # Auto-generate standard corporate email patterns if no emails were explicitly published on homepages
    if not emails and clean_domain:
        emails = [
            f"contact@{clean_domain}",
            f"info@{clean_domain}",
            f"careers@{clean_domain}",
            f"executive@{clean_domain}",
        ]

    # Strictly prefer named / non-generic executive emails over info@ / contact@"""

c = c.replace('# Strictly prefer named / non-generic executive emails over info@ / contact@', fallback_logic)

with open('skills/target_intelligence/tools.py', 'w', encoding='utf-8') as f:
    f.write(c)

print("Added corporate domain email fallbacks successfully!")
