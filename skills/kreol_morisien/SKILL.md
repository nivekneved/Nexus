# SKILL 12: `kreol_morisien` — Authentic Mauritian Kreol Language Engine

Assimilates the **2,166-entry Mauritian Kreol Dictionary** (`Mauritius_Creole_Dictionary.doc`, stored in SQLite FTS5 `local_ai/mau.db -> kreol_dict`) so **aiDeven** can understand, respond, translate, and pitch to local Mauritian users and businesses natively in **Kreol Morisien**, **English**, and **Français**.

## Tools
1. `lookup_kreol(query, limit=10)` — Instant bidirectional FTS5 search (Kreol → English or English → Kreol) with authentic example sentences.
2. `ground_kreol_context(user_text, limit=8)` — Extracts key tokens from a Kreol or English message and returns matching dictionary entries to ground LLM replies in authentic Mauritian Kreol vocabulary.
3. `kreol_stats()` — Returns total assimilated Kreol headwords and example sentences.
