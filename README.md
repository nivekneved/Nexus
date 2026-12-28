# aiDeven Autonomous Enterprise Operating System

**aiDeven** is a local-first, white-labelable, zero-fabrication AI Business Operating System (`UTC+4`, `MUR / Rs`).
It enforces total separation of concerns (**Data** in `nexus/data/` & `nexus/static/data/`, **HTTP/Business Logic** in `nexus/api/` & `nexus/core/`, **UI Design** in `nexus/static/css/`, `partials/`, & `js/`), `<= 700`-line modular files across the entire codebase, local Ollama inference (`copilot/runtime.py`), **21 executable skills** (`skills/`), **3 pluggable addons** (`addons/`), **11 Chief-of-Staff diagnostic functions** (`/api/chief/*`), and **94 automated tests** (including Playwright E2E).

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
