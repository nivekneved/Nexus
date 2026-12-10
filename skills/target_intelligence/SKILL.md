# SKILL 11: `target_intelligence` — Target Lock-On & Prospect Enrichment

Locks onto any Mauritius or regional target company, pulling every available detail from local databases (`mau.db`, `live_leads_sales_pipeline.json`, `leads_pipeline.json`, `contact_history.json`) plus polite live public website & DNS MX verification so Deven can pitch convincingly and send real emails directly from Stage 2.

## Tools
1. `lock_on_target(company_name, domain="")` — Pulls local phone/domain/email/BRN/contact history, checks public website for `mailto:` & `+230` phones & tech signals, verifies DNS MX deliverability, and returns a ready-to-sell Target Dossier.
2. `list_warm_leads(query="", limit=25)` — Returns prospects from `nexus/data/live_leads_sales_pipeline.json` & `leads_pipeline.json` that already have contact emails on file.
