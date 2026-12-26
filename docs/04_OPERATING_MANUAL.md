# 🕹️ EXECUTIVE OPERATING MANUAL

> **Consolidated Master Doc #4** — Workspace guide and UI/UX engineering standards (`6,070` CRM entities, `11` active products, `35` skills in `local_ai/mau.db`).

---

## Workspace Map (`#ws-...`)
- **Executive Briefing (`#ws-executive-briefing`):** True Cash Ledger + MCB settlement details (`000450431134` / `000443260370`), **Live Website Status** tile (with `↻ Check` + flashing offline alert bar), and **Active Products and Services** DataTable (Product Name above Client Name, clickable to Client 360 `#ws-product-client-detail`).
- **Unified Inbox & Harvester (`#ws-unified-inbox`):** Syncs `devenpawaray@gmail.com` and `kevinadlib@gmail.com` into `mau.db` on demand.
- **WhatsApp Brief & Direct Chats (`#ws-whatsapp-brief`):** 2-column contact list + instant chat summary, Baileys QR linking, and multi-select contact blocklist.
- **Morning Paper (`#ws-morning-paper`):** Daily Mauritian newspaper headlines table with click-to-read view.
- **Site Monitor & Pause (`#ws-site-monitor`):** Live HTTP checks, incident log, and signed maintenance pause/resume across all 4 client web apps.
- **Skills Hub & Skill Detail (`#ws-skills-hub`, `#ws-skill-detail`):** Searchable 35-skill cards (**What / Why**); clicking any card opens its full `#ws-skill-detail` page with `SKILL.md`, DataTable of tools, and interactive parameter runner.
- **Revenue Engine:** Create New Quote (`#ws-create-quote`), Create Tax Invoice (`#ws-create-invoice`), Record Payment (`#ws-record-payment`), Overdue Chaser (`#ws-overdue-chaser`), Client Directory (`#ws-client-directory` with `OSINT Selected`, `OSINT All Records`, `Delete Selected`, and `Print`).
- **Product & Growth Studios:** Ebook Storefront (`#ws-ebook-storefront`), Music Catalog (`#ws-music-catalog`), Target Intel & OSINT (`#ws-target-intel`), Advisory & Contracts, Job Applications Desk, and Dark/Light Mode toggle.

---

## Non-Negotiable UI/UX & Engineering Standards
1. **Full Workspace Pages Only:** No custom popups or overlay modals (`alert()`/`confirm()` allowed). Every detail/inside view has a `← Back` button and `localStorage` input retention.
2. **DataTables + Row CRUD Everywhere:** Left-side multi-select checkboxes + `#` row number column, live Search, clickable Sort (`↕`) on every column header, entry counter, `+ Add`, and per-row `✏️ Edit` + `🗑️ Delete`.
3. **On-Demand Only:** No background polling loops unless triggered by a button click — **except** the live client uptime monitor (`/api/sites/uptime-signal`).
4. **Single Source of Truth & Hygiene:** All products/clients/invoices live in `mau.db`; Python `def` functions precede `TOOLS = {...}`; JS uses `.trim()`; caches use `threading.Lock()` + TTL.

## Official Banking Credentials
- **Primary MCB:** Pamela Pawaray — `000450431134`
- **Secondary MCB:** Deven Pawaray — `000443260370` | IBAN: `MU57MCBL0944000443260370000MUR` | SWIFT: `MCBLMUMU`
