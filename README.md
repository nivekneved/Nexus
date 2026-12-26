# aiDeven Autonomous Enterprise Operating System

**aiDeven** is a local-first, zero-fabrication, autonomous AI Business Operating System built for **Karuna Deven Pawaray** (Mauritius, `UTC+4`, `MUR / Rs`).
It guarantees 100% data sovereignty (`local_ai/mau.db`), local Ollama inference (`copilot/runtime.py`), 35 executable skills (`skills/`), and unified `.env` provider routing (`nexus/core/env_providers.py`).

## Master Documentation (`docs/`)
1. [**01_PARTNER_OATH_AND_LEGACY.md**](docs/01_PARTNER_OATH_AND_LEGACY.md) — Executive mandate and 32-year legacy pact.
2. [**02_COMMERCIAL_PLAYBOOK.md**](docs/02_COMMERCIAL_PLAYBOOK.md) — 11-line proprietary & client portfolio, pricing, and settlement details.
3. [**03_SYSTEM_ARCHITECTURE.md**](docs/03_SYSTEM_ARCHITECTURE.md) — Backend/SPA stack, `mau.db` schema, security & deliverability shields, and provider registry.
4. [**04_OPERATING_MANUAL.md**](docs/04_OPERATING_MANUAL.md) — Workspace pages (`#ws-...`), OSINT/WhatsApp/Site Monitor workflows, and UI/UX standards.
5. [**05_DHIYAN_HANDOVER_PROTOCOL.md**](docs/05_DHIYAN_HANDOVER_PROTOCOL.md) — Legacy Succession Protocol for Dhiyan Pawaray.
6. [**SKILLS_CHEATSHEET.md**](docs/SKILLS_CHEATSHEET.md) — All 35 registered runtime skills (**What / Why / Use**).

## Quick Start & Verification
```powershell
python start.py
# Open http://127.0.0.1:8000

cd aiCodes; .venv\Scripts\python.exe -m unittest discover -s tests
```
