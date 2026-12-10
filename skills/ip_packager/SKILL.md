# Skill 1: `ip_packager` — Codebase-to-Asset Extraction

Turns existing production repositories (`travellounge.mu`, `whatsapp-flight-addon`, `med360.mu`, `ennrevennsourir.vercel.app`) into transferable, buyer-ready, multi-tenant SaaS assets.

## Tools
1. `scan_repo_architecture(repo_path, output_path="")` — Scans a local repository for stack, DB/Supabase migrations, third-party APIs, hosting configs (Vercel, Render, Docker, EAS), estimates monthly hosting cost, and generates a buyer-ready `ARCHITECTURE.md` with a Mermaid diagram.
2. `sanitize_for_whitelabel(repo_path, client_terms="")` — Scans for hardcoded client branding, domains, URLs, and potential hardcoded keys; generates a clean `.env.example` and a `tenant.config.json` template without modifying the source repo.
3. `generate_deal_room(asset_name, vertical="travel_dmc", language="both")` — Produces a bilingual (EN/FR) 1-page commercial pitch sheet, SaaS license vs. full IP buyout pricing tiers in **MUR / USD / EUR**, and a live demo walkthrough script.
