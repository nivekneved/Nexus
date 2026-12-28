# ⚙️ SOVEREIGN SYSTEM ARCHITECTURE

> **Consolidated Master Doc #3** — Layered architecture, `nexus/data/` repositories, `addons/`, white-label `tenant_config.json`, `mau.db` schema, OSINT importers, and security shields.

## 1. Layered Architecture (Total Separation of Concerns, All Files <= 700 Lines)
- **Data & Persistence Layer (`nexus/data/`):**
  - `db.py` (WAL mode + pooled/closing connection helpers), `dealroom_repo.py`, `prospects_repo.py`, `ops_repo.py`, `sites_repo.py`, `crm_repo.py`, `crm_write_repo.py`, `safe_contacts_repo.py`, `inbox_repo.py`, `chief_repo.py`.
  - **0 direct SQL leaks** in `nexus/api/` or `nexus/server.py`.
- **Core Business & Utilities (`nexus/core/`):**
  - `tenant_config.py` + `tenant_config.json` (white-label `brand`, `primary_issuer`, `issuers`, `settlement`).
  - `dpa_sanitizer.py` (DPA 2017 clean-room export stripping personal WhatsApp/identity data).
  - `chief_ops.py` (zero-regression gate, `<= 700`-line file cap check, API SQL leak scanner, white-label audit, receivables reconciliation, SLA health, daily cashflow brief, secret hygiene, pre-outreach safety check, morning execution plan).
  - `utils.py`, `http_pool.py` (shared `httpx` connection pooling), `email_guard.py`, `env_providers.py`, `addon_loader.py`.
- **Modular API Layer (`nexus/api/`):**
  - `sites.py`, `crm_products_routes.py`, `safe_contacts_routes.py`, `fin_docs_routes.py`, `whatsapp_inbox_routes.py`, `copilot_brief_routes.py`, `mind_ops_routes.py`, `dealroom.py`, `chief_ops_routes.py`, `tenant.py`, `addons.py`.
- **Pluggable Addons (`addons/` — 9 Modules):**
  - `ebooks_hub`, `job_applications`, `music_hub`, `osint_intel`, `overdue_chaser`, `sla_contracts`, `unified_inbox`, `webapps_hub`, `whatsapp_inbox`.
  - Toggleable at runtime via `/api/addons/{id}/toggle` from **Addons & Modules** (`#ws-addons-hub`).
- **Frontend SPA (`nexus/static/`):**
  - Shell `index.html` + semantic partials (`executive_crm_storefront.html`, `catalog_ops_quotes.html`, `billing_comms_jobs.html`, `monitor_hubs_help.html`, `safe_contacts_workspace.html`) assembled server-side.
  - Design System CSS: `css/styles.css`, `css/styles_components.css`, `css/styles_utilities.css` (5 color themes + Light/Dark mode).
  - Static UI Data: `data/ui_help.json` (merged with enabled addon `help.json` entries via `/api/addons/help`).
  - Semantic Modular JS: `core_telemetry.js`, `revenue_metrics.js`, `forms_protocols.js`, `sla_findoc_preview.js`, `crm_directory.js`, `safe_contacts_workspace.js`, `storefront_table.js`, `drip_jobs_sla.js`, `voice_dealroom_logs.js`, `tables_help_editor.js`, `dock_addons_visibility.js`, `ollama_skills_ledger.js`, `product_client_detail.js` + `app.js` (single `bootAiDevenApp()` hook, zero custom modals, `localStorage` state + resizable columns).

## 2. Production Database (`C:\Users\deven\AppData\Local\aiDeven\mau.db`)
- **Size & Engine:** `55.95 MB` SQLite (`journal_mode=wal`, `ANALYZE` + `PRAGMA optimize`, `27` indexes, `PRAGMA integrity_check=ok`).
- **`entities` (`16,842` MU & Rodrigues B2B, 26 cols):**
  - `13,387` phones (`79.5%`) · `4,840` social links (`28.7%`) · `4,455` domains (`26.5%`) · `3,585` emails (`21.3%`) · `2,839` BRN / `2,838` VAT (`16.9%`) · `497` WhatsApp (`3.0%`).
  - Quality tiers: **`932` Platinum** (email+phone+domain+BRN) · **`2,415` Gold** (email+phone+domain).
- **`international_entities` (`60,118` Africa + Global B2B, 26 cols aligned):**
  - `54,373` phones (`90.4%`) · `1,943` emails.
- **`mra_vat_registry` (`33,521`):** Official MRA BRN / legal name / VAT lookup table.
- **`safe_contacts` (`43,548` Personal Archive, 24 cols):** `43,246` MX-verified emails · `24,356` phones.
- **`products_catalog` (`11`):** Single source of truth for Web Apps, Music Albums, and Ebooks (`Rs 8,400/mo` baseline SLA).
- **`financial_documents` & `transactions_ledger` (`20` tx / `Rs 352,600 MUR`):** Quotes, tax invoices, and verified payments.
- **`client_sites` (`4`) & `site_incidents`:** Live uptime monitor & signed HMAC maintenance switch.
- **USB Backup Sync:** `.\scripts\sync_usb.ps1 -Drive G` → `G:\aiDeven_USB\data\mau.db` (online SQLite backup).

## 3. OSINT & Directory Importer Scripts (`scripts/`)
- `osint_enrich_entities.py` — live website + `--deep` contact-page enricher (emails, phones, WhatsApp, socials).
- `import_yelo_directory.py` — paginated `yelo.mu` categories & locations.
- `import_mcci_directory.py` — MCCI Chamber of Commerce members (`447`).
- `import_facture_vat_brn.py` — MRA VAT/BRN registry crawler (`33,521`).
- `import_expat_mu.py` — French `expat.com` Mauritius directory (`228` categories).
- `import_mu_jobboards.py` — `myjob.mu` (`795`) & `careers.mu` (`167`) hiring companies.
- `import_mu_associations.py` — `mauritiusfinance.com`, `mba.mu`, and `ahrim.mu` members.
- `import_africa_businesslist.py` — 8-country African B2B directory crawler (Kenya, Nigeria, Zambia, Zimbabwe, Ethiopia, Namibia, Rwanda, Seychelles).

## 4. Security, Privacy & Verification
- **Localhost Shield & Headers:** Blocks foreign `Host` headers, cross-site mutations, path traversal, and direct HTTP access to sensitive `/output/*` directories.
- **Email Bounce & Deliverability Shield (`nexus/core/email_guard.py`):** Pre-send syntax, synthetic/disposable blocking, `email_suppression`, and TTL-cached DNS MX verification.
- **Verification Suite (`114` Tests):**
```powershell
cd aiCodes; .venv\Scripts\python.exe -m unittest discover -s tests
```
