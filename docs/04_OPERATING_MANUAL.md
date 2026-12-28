# 🕹️ EXECUTIVE OPERATING MANUAL

> **Consolidated Master Doc #4** — Workspace guide, revenue & SLA workflows, and UI/UX engineering standards.

---

## Workspace Map (`#ws-...`)
- **Daily Command:** Executive Briefing (`#ws-executive-briefing`), Site Monitor & Pause (`#ws-site-monitor`), Skills Hub & Detail (`#ws-skills-hub`, `#ws-skill-detail`).
- **Connect (Unified Outreach):** Unified Inbox & Harvester (`#ws-unified-inbox`), WhatsApp Brief & Direct (`#ws-whatsapp-brief`), Prospects & OSINT (`#ws-target-intel`), Overdue Invoice Chaser (`#ws-overdue-chaser`).
- **Revenue Engine:** Quotes (`#ws-create-quote` → `#ws-quote-editor`), Invoices (`#ws-create-invoice` → `#ws-invoice-editor`), Payments (`#ws-record-payment` → `#ws-payment-editor`), FinDoc A4 Preview (`#ws-fin-doc-preview`), Client Directory (`#ws-client-directory` → `#ws-client-datasheet`), Client 360 (`#ws-product-client-detail`).
- **Product Hub & Marketing:** Turnkey Platform Hub (`#ws-turnkey-platforms`), Digital IP & Ebook Storefront (`#ws-ebook-storefront`), Music Sync & CD Catalog (`#ws-music-catalog`).
- **Intelligence & Governance:** Job Applications Desk (`#ws-job-applications`), Backup & System Audit (`#ws-disaster-recovery`), Goal Loop & Meta-Audit (`#ws-self-improvement`), QA Audit (`#ws-qa-audit`), Global Page Help (`#ws-page-help`).

---

## Non-Negotiable UI/UX & Engineering Standards
1. **Full Workspace Pages & Single Navigation:** No custom popups/modals (`alert()`/`confirm()` allowed). One dark-pill `← Back` button inside `.hero` on the right; one global `❓ Help` button in the top-right header strip opening `#ws-page-help`; `localStorage` state retention across reloads.
2. **DataTables, Resizable Columns & Row CRUD Everywhere:** Full `100%` width with text wrapping, **right-aligned Price/Value/Amount columns**, **drag-to-resize columns** (`initResizableTables`), **clickable rows** (`initClickableTableRows`), left-side multi-select checkboxes + `#` row number column, Search with native `<datalist>` autocomplete, clickable Sort (`↕`) on every column, entry counter, `+ Add`, `✏️ Edit`, and `🗑️ Delete`.
3. **Single-Line Toolbars & Collapsible Sections:** Every `.card-head` and filter toolbar uses `flex-wrap:nowrap`, `white-space:nowrap`; collapsible headers span `100%` width (`initCollapsibleCards`).
4. **On-Demand Only:** No background polling loops unless clicked — **except** `/api/sites/uptime-signal`.
5. **Total Separation of Concerns, `<= 700` Lines & Single-Result Helpers:**
   - All SQL in `nexus/data/`; static UI data in `nexus/static/data/` (`ui_help.json`) and `tenant_config.json`; utility CSS in `styles_utilities.css`.
   - Every `.py`, `.js`, `.css`, `.html` file `<= 700` lines; single `bootAiDevenApp()` hook; consolidated helpers in `nexus/core/utils.py` and `skills/travellounge/_shared.py`.
   - Automated gates: `audit_ui_ux_standards()`, `audit_html_js_integrity()`, `node --check`, and `94` unit + Playwright E2E tests.
6. **White-Label Branding & Multi-Theme:** Brand, issuers, logos, and primary settlement details live in `tenant_config.json`, with 5 color themes + Light/Dark mode.
