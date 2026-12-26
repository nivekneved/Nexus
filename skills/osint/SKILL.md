---
name: osint
description: Real Zero-Fabrication Multi-Anchor OSINT skill for Mauritius. Works from ANY starting anchor (full name, mobile/phone, email, or domain) using live DuckDuckGo/Bing web search, DNS MX/SPF/DMARC checks, TLS-verified website crawling, and verified LinkedIn/Facebook/Instagram/X discovery with zero fabricated fallbacks.
---

# Skill: OSINT (Real Multi-Anchor Zero-Fabrication Engine)

Enriches contacts and builds verified datasheets starting from **any single anchor**:
- Full name / company name only
- Mobile or landline number only
- Email address only
- Domain / website only
- Any combination of the above

## How It Works (5-Step Live Waterfall)
1. **Flexible Anchor Gate:** Accepts **any** non-empty anchor (`legal_name`, `phone`, `whatsapp`, `email`, or `domain`).
2. **Live Web Discovery (No API Key Required):** Queries DuckDuckGo HTML (with Bing HTML fallback) using the anchor + `"Mauritius"` to discover official websites, company titles, phone numbers, emails, and directory snippets.
3. **DNS & Mail Infrastructure:** Checks live `MX`, `SPF`, and `DMARC` records on any provided or discovered corporate domain.
4. **TLS-Verified Website Crawl:** Fetches homepage plus `/contact`, `/contact-us`, and `/about` (strict `CERT_REQUIRED` TLS) and extracts real emails, `+230` numbers, `wa.me` WhatsApp links, and direct social links.
5. **Verified Social Discovery (LinkedIn / Facebook / Instagram / X):** Runs targeted live searches for still-missing social platforms and accepts **only** URLs returned in live search results (never guesses slugs or fabricates fallbacks).

## Exported Tools
- `osint_ready_stats`: Read-only readiness breakdown of `local_ai/mau.db`.
- `osint_single_entity`: Run full live OSINT from **any** single anchor (`legal_name`, `domain`, `email`, `phone`, or `whatsapp`).
- `osint_enrich_mau_db`: Concurrent batch runner updating `local_ai/mau.db` and rebuilding `entities_fts`.
