# SKILL: storefront_cro_optimizer (Storefront CRO, Contrast Guard & Instant Product Cover Studio)

## PURPOSE
Eliminate every conversion killer on Karuna Deven Pawaray's digital storefronts (Beacons, PayPal/Stripe checkout pages, and white-label landing pages) so buyers see crisp covers, readable high-contrast Buy buttons, working links, and irresistible offers.

## TOOLS
1. `audit_button_contrast(bg_hex, fg_hex)` — Computes exact WCAG 2.1 contrast ratio (`AA >= 4.5:1`, `AAA >= 7.0:1`) and returns instant high-converting button palette fixes when a Buy/Sales label is unreadable.
2. `audit_storefront_url(url)` — Passive live scanner checking HTTP status, broken/missing images, empty/dead links, OpenGraph social preview tags, and CTA presence.
3. `generate_high_converting_offer(product_name, price_usd, audience, language="both")` — Generates buyer-ready EN/FR product copy (headline, 3 outcome bullets, instant-delivery proof, risk reversal, and crisp CTA).
4. `render_product_cover(title, subtitle, price_badge, output_png)` — Locally renders a luxury 1200×1200 dark-mode product cover image (`#080b12` obsidian + `#d4af37` gold + `#00f5d4` cyan) via PyMuPDF with zero external APIs or paid design subscriptions.
