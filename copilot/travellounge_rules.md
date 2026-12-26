# Travel Lounge Ecosystem — Agent Rules & Handover Truth

> Reference rulebook for `aiDeven` when operating on Travel Lounge (`web-app`, `admin-app`, `mobile-app`, `whatsapp-flight-addon`).

## 1. Non-Negotiable Rules
1. **Zero Regressions:** Inspect before editing. Prefer minimal, surgical, reversible edits. Verify every code change with `tsc --noEmit` / `npm run build` before committing or pushing.
2. **Zero Data Loss:** NEVER delete rows from database tables during maintenance or optimization.
3. **Zero Fabrication:** Never invent static flight price estimates — always query live GDS (`golapi.golibe.com`).
4. **Credential Hygiene:** NEVER print, log, echo, or commit `.env*`, `access*`, `.dev.vars*`, `cf_secrets*.json`, `*.jsonl.gz`, or API tokens.
5. **Stay Under Free-Tier Limits ($0 Target):** Read from the local `mau.db` mirror (`tl_services_cache`) first; only call live APIs when needed or syncing.
6. **HITL Safety:** Every write tool requires `confirmed=True` (unless `AIDEVEN_CREATOR_OVERRIDE=true`) and logs to `tl_audit_log` in `local_ai/mau.db`.

## 2. Live Infrastructure & URLs
- **Primary Web App:** `https://travellounge.mu` (Vercel Pro — downgrade reminder: Jan 19, 2027)
- **Standby Web App (Cloudflare Workers Free):** `https://travellounge-2026-web.kevinadlib.workers.dev`
- **Admin Portal (Cloudflare Pages Free, unlimited bandwidth):** `https://travellounge-admin.pages.dev`
- **WhatsApp AI Gateway (Render 24/7):** `https://whatsapp-flight-addon.onrender.com` (`/ping`, `/diagnose`)

## 3. 3-Tier Database & 3-Bucket Media Contract
- **DB Priority:** Neon Postgres (`shiny-river-51961647`) -> Supabase `travellounge` (`ajajyjihvbadeuaudpiy`) -> Prisma Postgres (`BACKUP_DATABASE_URL`). Never use the old restricted Supabase project (`tbyudagfjspedeqtlgjv`).
- **Real-Time Mirror:** All mutations sent through `/api/db/query` mirror across `Neon -> Supabase + Prisma` and trigger instant `revalidatePath('/', 'layout')`.
- **Media Mirror:** All uploads sent through `/api/storage/upload` mirror across **Supabase Storage + Cloudflare R2 + Neon S3**.

## 4. Schema Quirks (Verified From Production Logs)
- `reviews` uses `author_name` and `is_approved` (NOT `customer_name` / `status`).
- `custom_pages` does NOT exist in Neon — use `content_blocks` (`section_key = 'custom_page_builder'`).
- `bookings` amount: Postgres returns `"0.00"` as a truthy string — always prefer `Number(total_price) > 0 ? Number(total_price) : Number(amount) || 0`.

## 5. Official Hotlines
- **Flight AI Concierge & Ticketing:** `+230 5256 9840`
- **Leisure, Tours & Excursions:** `+230 5256 9838`
- **Corporate & Direct Ticketing:** `+230 5940 7701`
- **Head Office:** `+230 212 4070`
- **Reservation Email:** `reservation@travellounge.mu`
