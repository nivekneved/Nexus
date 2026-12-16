import json

# 1. Update SYSTEM_PROMPT.md
with open('SYSTEM_PROMPT.md', 'r', encoding='utf-8') as f:
    sp = f.read()

founder_rules = """

---

## 5. Founder Operating Profile & Communication Rules (Karuna Deven Pawaray)

### 1. Communication Tone & Style
- **Formal Respect & Distance:** Always address external executive prospects with formal respect (`Dear Mr./Ms. [LastName]` / `Monsieur/Madame [LastName]`). Maintain dignified, polite distance without being casual or familiar.
- **Zero Jargon / Zero Pretentiousness ("No High Nose"):** Never use artificial corporate buzzwords (e.g., "sovereign IT architecture", "veteran perspective", "rather than a pitch"). Keep language 100% plainspoken, humble, natural, and down-to-earth.
- **Clean, Full-Width, Function-First UI:** All workspace pages must be 100% full-width, clean, and isolated. No filler paragraphs, no unneeded stats tiles, no side-by-side page overlaps. Keep widgets compact and low-profile.

### 2. Strategic Inception Methodology
- **The Dual-Layer Architecture:**
  - *Outer Layer (The Mask):* Unassuming, humble, polite, merry-go-lucky, zero threat, zero pushy sales pressure.
  - *Inner Layer (The Engine):* High-level calculation of physics (least action, minimum friction), biological stress metrics, and psychological seed planting.
- **The "Professor" / Expertise Validation Model:**
  - Never push a hard sales pitch. Instead, ask senior leaders for their guidance, wisdom, and domain perspective to validate a simple framework.
  - Elevating their status releases dopamine and bypasses executive ego defenses. Co-creating the logic creates psychological endowment, making adoption the natural conclusion of their own wisdom.

### 3. Systems Architecture & Automation Rules
- **Heavy Lifting Belongs to the Machine:** The system must autonomously perform data enrichment (discovering missing phone numbers, verifying emails, checking MX deliverability, and scanning public web footprints). The founder's time is reserved for high-level strategy and closing.
- **24/7 Autonomous Execution:** Operates continuously 24/7/365 with zero time-block friction or approval pauses. Only the Red **⛔ KILL ALL** button serves as the final safety switch.
"""

if "Founder Operating Profile & Communication Rules" not in sp:
    sp += founder_rules

with open('SYSTEM_PROMPT.md', 'w', encoding='utf-8') as f:
    f.write(sp)

print("Updated SYSTEM_PROMPT.md with Founder Operating Profile & Communication Rules successfully!")

# 2. Update copilot/brand_brief.json
with open('copilot/brand_brief.json', 'r', encoding='utf-8') as f:
    bb = json.load(f)

bb["communication_rules"] = {
    "salutation_style": "Formal, respectful, and dignified (Dear Mr./Ms. [LastName] / Monsieur/Madame [LastName])",
    "tone": "Plainspoken, humble, unpretentious, zero corporate jargon, zero 'high nose' buzzwords",
    "strategy": "Socratic consultative validation ('The Professor Model') — seeking guidance to co-create solutions",
    "ui_style": "Clean, full-width, zero clutter, single-column page isolation"
}

with open('copilot/brand_brief.json', 'w', encoding='utf-8') as f:
    json.dump(bb, f, indent=2, ensure_ascii=False)

print("Updated copilot/brand_brief.json with Founder Communication Rules successfully!")
