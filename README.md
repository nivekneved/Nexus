# aiDeven — Local-First Business Operations OS

**aiDeven** is a self-hosted, white-labelable Business Operations OS (`UTC+4`, `MUR / Rs`) combining local SQLite CRM/billing/uptime management with a multi-provider AI orchestrator.
It does **not** train custom foundation model weights — inference runs via local **Ollama** (default) or optional cloud APIs (Gemini, OpenAI, DeepSeek, Ollama Cloud), which can be blocked via `AIDEVEN_SOVEREIGN_LOCAL_ONLY=true`.

Key specs: separated **Data** (`nexus/data/`, `nexus/static/data/`), **API/Logic** (`nexus/api/`, `nexus/core/`), and **UI** (`nexus/static/css/`, `partials/`, semantic JS modules), `<= 700`-line file cap, **21 skills** (`skills/`), **7 pluggable addons** (`addons/` with live `503` disable guard), **11 diagnostic functions** (`/api/chief/*`), **24 test modules** (`tests/`), and a `.bat`-launched first-run onboarding flow (`SETUP_FIRST_TIME.bat` + `#ws-settings` + `/api/system/preflight`).

## Master Documentation (`docs/`)
1. [**01_PARTNER_OATH_AND_LEGACY.md**](docs/01_PARTNER_OATH_AND_LEGACY.md) — Executive mandate and legacy pact.
2. [**02_COMMERCIAL_PLAYBOOK.md**](docs/02_COMMERCIAL_PLAYBOOK.md) — 11-line proprietary & client portfolio, pricing, and settlement details.
3. [**03_SYSTEM_ARCHITECTURE.md**](docs/03_SYSTEM_ARCHITECTURE.md) — Layered architecture (`nexus/data/`, `nexus/core/`, `nexus/api/`, `addons/`), white-label `tenant_config.json`, `mau.db` schema, security & deliverability shields.
4. [**04_OPERATING_MANUAL.md**](docs/04_OPERATING_MANUAL.md) — Workspace map (`#ws-...`), Quotes/Invoices/Payments/PDF & Sendout workflows, and UI/UX engineering standards.
5. [**05_DHIYAN_HANDOVER_PROTOCOL.md**](docs/05_DHIYAN_HANDOVER_PROTOCOL.md) — Legacy Succession Protocol.
6. [**SKILLS_CHEATSHEET.md**](docs/SKILLS_CHEATSHEET.md) — All registered runtime skills (**What / Why / Use**).

## Quick Start & Verification
```powershell
python start.py
# Open http://127.0.0.1:8000

cd aiCodes; .venv\Scripts\python.exe -m unittest discover -s tests
```
