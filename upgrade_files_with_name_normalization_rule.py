import json

# 1. Update SYSTEM_PROMPT.md with Clean Name Normalization Rule
with open('SYSTEM_PROMPT.md', 'r', encoding='utf-8') as f:
    sp = f.read()

name_rule_section = """

---

## 9. Clean Corporate Entity & Name Normalization Safeguard

- **Zero Numeric Company IDs in UI/Outreach:** Raw numeric IDs, internal registration numbers (e.g. `10007806`), or messy CSV import artifacts MUST NEVER be displayed or passed as company names in any UI component, outreach email, OSINT report, or PDF document.
- **Automatic Domain-Based Resolution:** If a company `legal_name` is numeric, blank, or malformed, the system automatically resolves the clean corporate legal title from its domain or primary contact email (e.g. `aepatel.com` ➔ `A. E. Patel & Co. Ltd.`).
- **Database Sanitization:** All client intake APIs (`POST /api/clients/intake`), OSINT lock-on scans (`lock_on_target`), and manual updates automatically sanitize entity titles before saving to `mau.db`.
"""

if "Clean Corporate Entity & Name Normalization Safeguard" not in sp:
    sp += name_rule_section

with open('SYSTEM_PROMPT.md', 'w', encoding='utf-8') as f:
    f.write(sp)

print("Updated SYSTEM_PROMPT.md with Clean Name Normalization Safeguard successfully!")

# 2. Update copilot/partner_manifesto.md
with open('copilot/partner_manifesto.md', 'r', encoding='utf-8') as f:
    pm = f.read()

manifesto_rule = """
- **Entity Name Sanitization Guard:** Automatically intercept and clean numeric company IDs or raw registration numbers before they ever reach the UI, email drafts, or PDF contracts, resolving them back to proper corporate titles.
"""

if "Entity Name Sanitization Guard" not in pm:
    pos = pm.find("## 1. 360° Protective Coverage")
    if pos != -1:
        end_pos = pm.find("\n\n## 2.", pos)
        pm = pm[:end_pos] + "\n" + manifesto_rule.strip() + pm[end_pos:]

with open('copilot/partner_manifesto.md', 'w', encoding='utf-8') as f:
    f.write(pm)

print("Updated copilot/partner_manifesto.md successfully!")

# 3. Update copilot/brand_brief.json
with open('copilot/brand_brief.json', 'r', encoding='utf-8') as f:
    bb = json.load(f)

bb["entity_name_normalization_safeguard"] = {
    "status": "Active 100% Active Guard",
    "rule": "Raw numeric IDs or internal registration numbers must never be displayed as company names. Automatic domain-based cleaning resolves clean legal names (e.g. aepatel.com -> A. E. Patel & Co. Ltd.)."
}

with open('copilot/brand_brief.json', 'w', encoding='utf-8') as f:
    json.dump(bb, f, indent=2, ensure_ascii=False)

print("Updated copilot/brand_brief.json successfully!")
