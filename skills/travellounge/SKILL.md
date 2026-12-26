# Skill: `travellounge` — Travel Lounge Ecosystem Bridge (Phase 1 Read + Phase 2 HITL Writes)

Connects `aiDeven` (100% pure Python stdlib, zero Node/raw DB keys) to the Travel Lounge ecosystem over HTTPS using `/api/db/query` and `/api/storage/upload`, automatically preserving the **3-Tier DB Mirror (`Neon -> Supabase -> Prisma`)**, **3-Bucket Media Mirror (`Supabase + R2 + Neon S3`)**, **SQL identifier validation**, **XSS sanitization**, and **5-min ISR revalidation**.

## Optional `.env` Configuration (Never Commit!)
- `TL_API_BASE_URL` (default: `https://travellounge-2026-web.kevinadlib.workers.dev`)
- `TL_FALLBACK_URL` (default: `https://travellounge.mu`)
- `TL_ADMIN_API_SECRET` or `TL_SESSION_TOKEN` (required only for admin reads & Phase 2 writes)
- `AIDEVEN_CREATOR_OVERRIDE` (`true` allows autonomous writes; `false` enforces `confirmed=True` HITL gate)

## Phase 1 — Read, Telemetry & Local `mau.db` Cache Tools (Auto-Run)
1. `tl_health_check()` — Checks `travellounge.mu`, Cloudflare Worker, Cloudflare Pages Admin, Worker DB proxy, and WhatsApp Render `/ping`.
2. `tl_sync_services_cache(limit=500)` — Pulls active services into `tl_services_cache` inside `local_ai/mau.db` so daily Q&A uses **0 cloud requests**.
3. `tl_search_services(query="", service_type="", limit=20, force_live=False)` — Searches local `mau.db` cache first (auto-syncs if empty or `force_live=True`).
4. `tl_get_site_settings(key="")` — Reads public `site_settings` configuration.
5. `tl_get_local_audit_log(limit=30)` — Reads the local `tl_audit_log` table in `mau.db`.

## Phase 2 — Admin Read & HITL Write Tools
6. `tl_get_bookings(status="", limit=25)` — Lists recent bookings (requires `TL_ADMIN_API_SECRET` or `TL_SESSION_TOKEN`). Computes safe amount (`total_price > 0 ? total_price : amount`).
7. `tl_get_inquiries(limit=25)` — Lists recent customer inquiries (requires admin auth).
8. `tl_update_booking_status(booking_id, status, confirmed=False)` — Updates booking status (`Pending`, `Confirmed`, `Completed`, `Cancelled`). **HITL gated + audited.**
9. `tl_toggle_service_active(service_id, is_active, confirmed=False)` — Publishes or pauses a service. **HITL gated + audited.**
10. `tl_update_service_pricing(pricing_id, price=None, is_stop_sell=None, confirmed=False)` — Updates a `service_pricing` row's `price` and/or `is_stop_sell`. **HITL gated + audited.**
11. `tl_upload_media(local_file_path, folder="services", confirmed=False)` — Uploads a local image (`jpg`, `png`, `webp`, `gif`, `avif`, `pdf`, <= 15 MB) to `/api/storage/upload` (3-bucket mirror). **HITL gated + audited.**
12. `tl_upsert_editorial_post(title, slug, content_html, is_published=False, post_id="", confirmed=False)` — Creates or updates an article in `editorial_posts` (draft by default). **HITL gated + audited.**
