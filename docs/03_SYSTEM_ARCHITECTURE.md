# ⚙️ SOVEREIGN SYSTEM ARCHITECTURE

> **Consolidated Master Doc #3** — Current codebase architecture, databases, security shields, and provider registry.

## 1. Core Technical Stack
- **Frontend SPA:** `nexus/static/index.html`, `nexus/static/css/styles.css`, `nexus/static/js/app.js` (with Dark/Light theme toggle, URL hash + `localStorage` state persistence, and zero custom popups/modals).
- **Backend API:** FastAPI + Uvicorn (`nexus/server.py`, `nexus/api/sites.py`) on `http://127.0.0.1:8000` with `GZipMiddleware` and SQLite WAL mode.
- **AI & Skill Runtime (`copilot/runtime.py`):** Local-first Ollama inference + **35 registered skills** (`skills/`), deterministic `auto_route_skill()`, and `Deven Voice` gate (`copilot/voice_gate.py`).
- **Unified Provider Registry (`nexus/core/env_providers.py`):** Reads `.env` safely (zero hardcoded secrets) for `ollama_local`, `ollama_cloud`, `gemini`, `openai`, `deepseek`, `smtp_primary`/`smtp_secondary` (`devenpawaray@gmail.com` & `kevinadlib@gmail.com`), `resend`, `green_api`, `github`, `supabase`, `gumroad`, and `amazon_associates` (`amazondev044-20`). Exposed via `GET /api/system/providers` and live-checked on demand via `GET /api/system/providers/validate`.
- **Direct WhatsApp Bridge (`whatsapp_bridge/`):** Optional local Node.js Baileys bridge (`sync_whatsapp.mjs`) for personal/direct WhatsApp sync and QR linking into `mau.db` (`whatsapp_messages`, `whatsapp_blocked_contacts`).

## 2. Single Consolidated Database (`local_ai/mau.db`)
- **`entities` (6,070):** Mauritian corporate/CRM directory (`4,147` OSINT-enriched, `2,662` with live emails, `2,394` MX-verified, `1,500` synthetic placeholder rows quarantined, `0` malformed syntax).
- **`products_catalog` (11):** Single source of truth for all Web Apps, Music Albums, and Ebooks.
- **`financial_documents` (9) & `transactions_ledger` (17):** Quotes, tax invoices, and verified payments.
- **`client_sites` (4):** Live uptime monitor targets (`travellounge.mu`, `whatsapp-flight-addon.onrender.com`, `med360.mu`, `ennrevennsourir.org`) via `/api/sites/uptime-signal` and `/api/sites/check`.
- **`whatsapp_messages` (2,001) & `whatsapp_blocked_contacts`:** Local WhatsApp inbox and contact blocklist.
- **`email_suppression` (1,488):** Permanently blocked dead/no-MX/bounced domains & addresses.
- **`kreol_dict` (2,166):** Bidirectional Mauritian Kreol FTS5 dictionary.
- **Snapshots:** `local_ai/mau.db.bak_20261226` + `nexus/core/backup.py`.

## 3. Security, Privacy & Deliverability Guardrails
- **Localhost Shield & Headers:** Blocks foreign `Host` headers, cross-site mutations, path traversal, and direct HTTP access to `/output/invoices/`, `/output/case_files/`, `/output/job_applications/`, `/output/reports/`.
- **Email Bounce & Deliverability Shield (`nexus/core/email_guard.py`):** Pre-send gate on `POST /api/deals/send-email` and `OutreachAutopilot` enforcing strict syntax, synthetic/disposable blocking, `email_suppression` checks, TTL-cached DNS MX verification, and automatic suppression on SMTP hard bounces.
- **Connected Founder Profiles (`copilot/brand_brief.json`):** `linkedin.com/in/devenpawaray`, `mu.linkedin.com/in/devenpawaray`, `mu.linkedin.com/in/pawaray-deven-715790b2/fr`, `mu.linkedin.com/in/kevinadlib`.

## 4. Launch & Verification
```powershell
python start.py
# Open http://127.0.0.1:8000

cd aiCodes; .venv\Scripts\python.exe -m unittest discover -s tests
```
