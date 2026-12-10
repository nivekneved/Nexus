# Skill 3: `workflow_productizer` — Fixed-Scope Automation Blueprints

Packages repeatable integrations (WhatsApp booking webhooks, booking engine iframes, AI triage portals, cloud-only iOS EAS builds) into fixed-scope, outcome-priced products.

## Tools
1. `scaffold_blueprint(blueprint_type, target_dir, client_slug="acme")` — Generates a ready-to-deploy boilerplate project (`whatsapp_webhook`, `booking_iframe_wrapper`, or `triage_portal`) with `tenant.config.json`, `.env.example`, and cloud deploy config.
2. `generate_cloud_ios_eas_plan(app_name, bundle_id)` — Windows-first / No-Mac cloud iOS build configuration (`eas.json` + App Store Connect release checklist).
3. `translate_to_roi_copy(technical_feature, target_industry="travel_agency", language="both")` — Rewrites technical jargon into executive ROI sales copy (EN/FR).
