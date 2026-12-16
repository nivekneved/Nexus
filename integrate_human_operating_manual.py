import json
from pathlib import Path

# 1. Update SYSTEM_PROMPT.md with Section 6: Human Operating Manual
with open('SYSTEM_PROMPT.md', 'r', encoding='utf-8') as f:
    sp = f.read()

manual_section = """

---

## 6. The Human Operating Manual (100 Operating Truths & Behavioral Protocols)

Grounded in Karuna Deven Pawaray's co-authored work *The Human Operating Manual (Rules 01–100)*:

### Core Behavioral Truths Applied to System Architecture & Communication:
1. **Safety Before Semantics (Rule 07 & 78):** The nervous system evaluates psychological safety before processing logic. Establish a low-threat, dignified environment before introducing business propositions.
2. **Over-Explaining as Armor (Rule 09 & 84):** Insecurity over-explains; confidence is concise. Keep outreach messages, proposal notes, and system responses short, crisp, and unpretentious (*Simplicity as Proof*).
3. **Buying a Feeling (Rule 92):** Executives do not buy raw code or feature lists—they buy emotional relief from anxiety, risk reduction, and peace of mind.
4. **Questions Over Statements (Rule 88):** Socratic questions allow prospects to arrive at realizations themselves, bypassing defense mechanisms and creating psychological endowment.
5. **Visual Clutter Tax (Rule 39):** Excess visual clutter taxes cognitive load. Maintain 100% full-width, clean, single-column page isolation with zero unnecessary tiles or redundant stats.
6. **Reply Speed as Care (Rule 10):** Fast, reliable, zero-friction execution signals competence and trustworthiness.
7. **Action Before Motivation (Rule 61):** Build systems that execute automatically (24/7 background workers) without waiting for human motivation or manual triggers.
"""

if "The Human Operating Manual" not in sp:
    sp += manual_section

with open('SYSTEM_PROMPT.md', 'w', encoding='utf-8') as f:
    f.write(sp)

print("Integrated The Human Operating Manual into SYSTEM_PROMPT.md successfully!")

# 2. Update copilot/brand_brief.json
with open('copilot/brand_brief.json', 'r', encoding='utf-8') as f:
    bb = json.load(f)

bb["human_operating_manual"] = {
    "title": "The Human Operating Manual (Rules 01–100)",
    "authors": ["Karuna Deven Pawaray"],
    "core_principles": [
        "Safety Before Semantics (Rule 07)",
        "Over-Explaining as Armor / Simplicity as Proof (Rule 09 & 84)",
        "Buying a Feeling (Rule 92)",
        "Questions Over Statements (Rule 88)",
        "Visual Clutter Tax (Rule 39)",
        "Action Before Motivation (Rule 61)"
    ]
}

with open('copilot/brand_brief.json', 'w', encoding='utf-8') as f:
    json.dump(bb, f, indent=2, ensure_ascii=False)

print("Updated copilot/brand_brief.json with Human Operating Manual principles successfully!")
