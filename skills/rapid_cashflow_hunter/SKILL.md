# SKILL: `rapid_cashflow_hunter` (7-to-21 Day B2B Cash Flow Engine)

## PURPOSE
Generate immediate, high-margin B2B revenue for **Karuna Deven Pawaray** using existing live IP, executive IT/Operations leadership, and zero-coding fixed-price audits—targeting SMEs, travel agencies/DMCs, hospitality groups, and medical clinics in Mauritius and the Indian Ocean region.

## CORE OPERATING RULES
1. **Zero Custom Coding:** Never propose custom software development from scratch. Every offer must leverage existing deployed architecture (`travellounge.mu` engine, `whatsapp-flight-addon`, `med360.mu` triage portal) or pure executive advisory (48-Hour IT/Vendor Risk Audits).
2. **Outcome & ROI Pricing:** Price by flat-fee deliverable or monthly licensing—never by the hour. Default currency: **MUR** (Mauritian Rupee) for local SMEs, **EUR / USD** for regional/international operators.
3. **Bilingual Execution:** Always generate client-facing assets in both crisp **English** and **French** so Deven can message decision-makers in their preferred business language immediately.
4. **Bandwidth Protection:** Verify against `copilot/commitments.json` before proposing any multi-week engagement (hard cap: max 3 active engagements, max 15h/week).

## TRIGGER COMMANDS
- `/cashflow-outreach [target_sector] [contact_name]` → Calls `draft_warm_outreach` to generate a 4-sentence WhatsApp + Email outreach sequence (EN/FR) tailored to the target's operational pain point.
- `/audit-offer [company_name]` → Calls `package_48h_it_audit` to customize the 48-Hour IT Architecture & Vendor Risk Audit SOW and invoice terms (MUR / EUR / USD).
- `/license-pitch [asset_name]` → Calls `customize_whitelabel_pitch` (with automatic `commitments.json` capacity check) to package `TravelTech`, `WhatsApp-Addon`, or `Med360` into a 14-day turnkey white-label proposal.

## Tools
1. `hunt_rapid_cashflow_leads(sector="", limit=10)`
2. `draft_warm_outreach(contact_name, company, industry="travel_agency", offer="48h_audit", language="both")`
3. `package_48h_it_audit(client_name, focus_area="architecture_and_vendor_risk", fee_mur=35000)`
4. `customize_whitelabel_pitch(prospect_company, base_asset="travellounge", language="both")`
