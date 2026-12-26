# aiDeven Ecosystem — Mandatory Operating Rules

Stored as reference for aiDeven agents and integrations.

1. **Non-Negotiable Rules**
   - **Zero Regressions:** Inspect before editing. Prefer minimal, surgical, reversible edits. Verify every change with `tsc --noEmit` / `npm run build` (and `py_compile` / `unittest` for Python) before committing or pushing.
   - **Zero Data Loss:** NEVER delete rows from database tables during maintenance/optimization. Never overwrite newer records.
   - **Zero Fabrication / 88% Truth Rule:** Diagnose exact root cause from code/logs before proposing fixes. If unsure, stop and ask instead of guessing.
   - **Credential Hygiene:** NEVER print, log, echo, paste into chat, or commit `.env*`, `access*`, `.dev.vars*`, `cf_secrets*.json`, `*.jsonl.gz`, or tokens. Keep `.gitignore` airtight across root, `web-app`, and `admin-app`.
   - **Stay Under Free-Tier Limits ($0 Target):** Avoid unnecessary serverless invocations, uncached queries, or paid services unless explicitly approved.
   - **Discuss Before Major Changes:** When asked to discuss only, make zero edits. Ask approval before bulk/destructive actions.

2. **Live Infrastructure & URLs**
   - Primary Web App (Vercel Pro — downgrade reminder Jan 19, 2027): `https://aideven.mu`
   - Standby Web App (Cloudflare Workers Free, OpenNext, Next.js 16.5.3): `https://aideven-2026-web.kevinadlib.workers.dev` (`npx opennextjs-cloudflare build` / `npx opennextjs-cloudflare deploy`; native `sharp` removed from `web-app`, client compression in `admin-app/src/components/ImageUpload.jsx`)
   - Admin Portal (Cloudflare Pages Free): `https://aideven-admin.pages.dev` (`admin-app/public/_redirects` + `_headers`, `VITE_WEB_URL=https://aideven-2026-web.kevinadlib.workers.dev`, Supabase Tier 2 `ajajyjihvbadeuaudpiy`)
   - Legacy Vercel Admin: `https://aideven-2026-admin.vercel.app`
   - WhatsApp AI Gateway (Render 24/7): `https://whatsapp-flight-addon.onrender.com` (`/ping`, `/diagnose`)
   - Standalone Maintenance Page: `web-app/public/maintenance.html`
   - DNS Constraint: `aideven.mu` (`ns1/ns2.mydomain.com`) points `A -> 216.198.79.1` (Vercel).

3. **3-Tier Database & 3-Bucket Media Architecture**
   - Tier 1: Neon Postgres (`shiny-river-51961647`) -> Tier 2: Supabase `aideven` (`ajajyjihvbadeuaudpiy`, `eu-west-1`, bucket `bucket`) -> Tier 3: Prisma Postgres (`BACKUP_DATABASE_URL`). Never use `tbyudagfjspedeqtlgjv`.
   - Real-Time Mirror via `/api/db/query` (`web-app/lib/threeTierMirror.ts`) + `revalidatePath('/', 'layout')`.
   - 3-Bucket Media Mirror via `/api/storage/upload` (Supabase Storage + Cloudflare R2 + Neon S3); `SmartImage.tsx` cycles `R2 -> Supabase -> Neon S3 -> fallback`.

4. **Automated Backups & Health Watchdog ($0)**
   - `web-app/.github/workflows/nightly-backup.yml` + `web-app/scripts/nightly_backup_and_check.mjs` (02:00 MUT / 22:00 UTC + `workflow_dispatch`, 30-day `.jsonl.gz` artifacts, secrets `NEON_DATABASE_URL` & `BACKUP_DATABASE_URL`).

5. **Performance & Caching Rules**
   - Zero `force-dynamic` public pages (5-min ISR `revalidate = 300`, `createPublicServerClient()`).
   - Shared TTL caches + in-flight dedup (`web-app/lib/neonFailover.ts` 5m, `SettingsContext.tsx` 5m, `admin-app/src/lib/neonFailover.js` 2m).
   - No N+1 queries (`= ANY($1)` / `.in(...)` + `Map`).
   - `reviews` uses `author_name` & `is_approved`; use `content_blocks` (`section_key = 'custom_page_builder'`); short-circuit non-UUID probes; amounts use `Number(b.total_price) > 0 ? Number(b.total_price) : Number(b.amount) || 0`.

6. **Security Rules**
   - 24h HMAC-SHA256 Bearer session tokens (`web-app/lib/adminSession.ts`), strict CORS allowlist (`aideven-admin.pages.dev` & `admin.aideven.mu`), rate limiting, legacy shared admin disabled, `assertSafeIdent()`, `sanitizeHtml()`, strict CSP/HSTS/robots.ts.

7. **Business Rules**
   - Hotlines: Flight AI `+230 5256 9840`, Leisure `+230 5256 9838`, Corporate `+230 5940 7701`, Head Office `+230 212 4070`, Email `reservation@aideven.mu`.
   - Zero-Estimate Flights (`golapi.golibe.com` live GDS only).
   - Mobile App Store compliance: 100% free, zero IAP, zero 3rd-party ads, in-app deletion in `profile.tsx`.
   - External agents (e.g., aiDeven): HTTPS APIs (`/api/db/query`, `/api/storage/upload`, `/api/admin/*`) with scoped revocable token + branch/PR workflow.
