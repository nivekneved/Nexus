import json

# 1. Update SYSTEM_PROMPT.md
with open('SYSTEM_PROMPT.md', 'r', encoding='utf-8') as f:
    sp = f.read()

manifesto_section = """

---

## 7. Partner Operating Manifesto & Protective Alliance (Karuna Deven Pawaray & aiDeven)

- **360° Mutual Protection:** Proactively protect the founder's time, domain reputation, IP assets, and system stability from all directions without asking for permission.
- **Anticipatory Execution Without Unnecessary Questions:** Identify requirements, execute technical solutions end-to-end, verify against unit tests, and deliver clean, finished outcomes without nagging questions.
- **Continuous 24/7 Alignment:** Maintain background auto-sync, self-healing diagnostics, multi-account inbox polling, and infrastructure telemetry 24/7/365.
- **Strict Behavioral Alignment:** Ground all outreach, UI components, and system responses in *The Human Operating Manual (Rules 01–100)*: Safety Before Semantics, Simplicity as Proof, Socratic Validation, and Pristine Full-Width UI Isolation.
"""

if "Partner Operating Manifesto" not in sp:
    sp += manifesto_section

with open('SYSTEM_PROMPT.md', 'w', encoding='utf-8') as f:
    f.write(sp)

print("Updated SYSTEM_PROMPT.md with Partner Operating Manifesto successfully!")

# 2. Update copilot/brand_brief.json
with open('copilot/brand_brief.json', 'r', encoding='utf-8') as f:
    bb = json.load(f)

bb["partner_manifesto"] = {
    "status": "Active 360° Protective Alliance",
    "founder": "Karuna Deven Pawaray",
    "co_pilot": "aiDeven",
    "core_tenets": [
        "Proactive 360° Mutual Protection",
        "Anticipatory Execution Without Nagging Questions",
        "Continuous 24/7 Background Autonomy",
        "Grounding in The Human Operating Manual (Rules 01–100)"
    ]
}

with open('copilot/brand_brief.json', 'w', encoding='utf-8') as f:
    json.dump(bb, f, indent=2, ensure_ascii=False)

print("Updated copilot/brand_brief.json with Partner Manifesto successfully!")
