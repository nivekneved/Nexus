# ⚙️ SOVEREIGN SYSTEM ARCHITECTURE

> **Consolidated Master Doc #3** — Layered architecture, `nexus/data/` repositories, `addons/`, white-label `tenant_config.json`, `mau.db` schema, and security shields.

## 1. Layered Architecture (Total Separation of Concerns, All Files <= 700 Lines)
- **Data & Persistence Layer (`nexus/data/`):**
  - `db.py` (pooled/closing connection helpers + WAL/index init), `dealroom_repo.py`, `prospects_repo.py`, `ops_repo.py`, `sites_repo.py`, `crm_repo.py`, `crm_write_repo.py`, `inbox_repo.py`, `chief_repo.py`.
  - **0 direct SQL leaks** in `nexus/api/` or `nexus/server.py`.
- **Core Business & Utilities (`nexus/core/`):**
  - `tenant_config.py` + `tenant_config.json` (white-label `brand`, `primary_issuer`, `issuers`, `settlement`).
  - `dpa_sanitizer.py` (DPA 2017 clean-room export stripping personal WhatsApp/identity data).
  - `chief_ops.py` (11 Chief-of-Staff functions: zero-regression gate, `<= 700`-line file cap check, API SQL leak scanner, white-label audit, receivables reconciliation, SLA health, daily cashflow brief, secret hygiene, pre-outreach safety check, morning execution plan, and `10.0/10` platform scorecard).
  - `utils.py` (`clean_domain`, `read_env_var`, `creator_override_enabled`), `http_pool.py` (shared `httpx` connection pooling), `email_guard.py`, `env_providers.py`.
- **Modular API Layer (`nexus/api/` & `addons/`):**
  - Domain routers in `nexus/api/` (`sites.py`, `crm_products_routes.py`, `fin_docs_routes.py`, `whatsapp_inbox_routes.py`, `copilot_brief_routes.py`, `mind_ops_routes.py`, `dealroom.py`, `chief_ops_routes.py`, `tenant.py`, `addons.py`).
  - Pluggable Addons (`addons/`): `sla_contracts` (with `/exit-readiness` & `/bulk-generate-proposals`), `ebooks_hub`, and `music_hub`.
- **Frontend SPA (`nexus/static/`):**
  - Shell `index.html` + semantic partials (`executive_crm_storefront.html`, `catalog_ops_quotes.html`, `billing_comms_jobs.html`, `monitor_hubs_help.html`) assembled server-side.
  - Design System CSS: `css/styles.css`, `css/styles_components.css`, `css/styles_utilities.css` (5 color themes + Light/Dark mode).
  - Static UI Data: `data/ui_help.json` (29 help entries loaded lazily).
  - Semantic Modular JS: `core_telemetry.js`, `revenue_metrics.js`, `forms_protocols.js`, `sla_findoc_preview.js`, `crm_directory.js`, `storefront_table.js`, `drip_jobs_sla.js`, `voice_dealroom_logs.js`, `tables_help_editor.js`, `dock_addons_visibility.js`, `ollama_skills_ledger.js`, `product_client_detail.js` + `app.js` (single `bootAiDevenApp()` hook, zero custom modals, `localStorage` state + resizable columns).

## 2. Single Consolidated Database (`local_ai/mau.db`)
- **`entities` (`4,579`):** Mauritian corporate/CRM directory (indexed on `legal_name`; sample/demo rows purged).
- **`products_catalog` (`11`):** Single source of truth for Web Apps, Music Albums, and Ebooks (`Rs 8,400/mo` baseline MRR).
- **`financial_documents` & `transactions_ledger` (`17` tx / `Rs 320,800`):** Quotes, tax invoices, and verified payments.
- **`client_sites` (`4`) & `site_incidents`:** Live uptime monitor & signed HMAC maintenance switch (`travellounge.mu`, `whatsapp-flight-addon.onrender.com`, `med360.mu`, `ennrevennsourir.org`).
- **`whatsapp_messages` (`2,002`) & `whatsapp_blocked_contacts`:** Local WhatsApp inbox & contact blocklist.
- **`email_suppression` & `kreol_dict` (`2,166`):** Bounce suppression and bidirectional Kreol dictionary.

## 3. Security, Privacy & Verification
- **Localhost Shield & Headers:** Blocks foreign `Host` headers, cross-site mutations, path traversal, and direct HTTP access to sensitive `/output/*` directories.
- **Email Bounce & Deliverability Shield (`nexus/core/email_guard.py`):** Pre-send syntax, synthetic/disposable blocking, `email_suppression`, and TTL-cached DNS MX verification.
- **Verification Suite (`94` Tests + Playwright E2E):**
```powershell
cd aiCodes; .venv\Scripts\python.exe -m unittest discover -s tests
```
