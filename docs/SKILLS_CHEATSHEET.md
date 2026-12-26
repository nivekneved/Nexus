# aiDeven Skills Cheatsheet (All 35 Skills)

> Compact 3-line quick reference (**What / Why / Use**) for switching cleanly between projects.  
> Invoke registered skills via `run_tool("<skill>", "<tool>", ...)` or `POST /api/copilot/run/<skill>/<tool>`.

---

## Part A — Registered Runtime Skills (All 35 Active in `copilot/runtime.py`)

### 1. `advisory_engine`
- **What:** Anti-coding gatekeeper, EN/FR Fractional CTO SOW builder, and vendor/PR auditor.
- **Why:** Keeps you out of low-leverage coding and turns oversight into high-margin retainers.
- **Use:** `filter_request`, `build_fractional_cto_sow`, `audit_vendor_proposal`

### 2. `bandwidth_guardian`
- **What:** Monitors all products & client sites (`products_catalog` + `client_sites`) and logs alerts if any go offline.
- **Why:** Catches downtime across your entire product portfolio immediately before customers notice.
- **Use:** `monitor_products_uptime`, `get_offline_products`, `check_commitments`, `check_time_block`, `weekly_leverage_audit`

### 3. `content_monetizer`
- **What:** Generates B2B VSL scripts, FFmpeg 9:16 videos, board PDFs, white-label packs, and sales sequences.
- **Why:** Turns 20+ years of IT ops experience into zero-budget commercial assets.
- **Use:** `write_b2b_vsl_script`, `render_local_video`, `generate_board_briefing_pdf`, `package_whitelabel_skill_pack`, `build_b2b_sales_sequence`

### 4. `content_studio`
- **What:** Manages brand brief, viral hooks, 0–100 post grading, 5-day repurposing, and 9:16 storyboards.
- **Why:** Keeps daily marketing output consistent without cloud copywriting tools.
- **Use:** `get_or_update_brand_brief`, `generate_viral_hooks`, `write_and_grade_post`, `repurpose_content`, `create_video_storyboard`

### 5. `digital_ip_monetizer`
- **What:** Extracts executive playbooks, builds 90-min clarity funnels, and drafts enterprise MSAs.
- **Why:** Packages your know-how into repeatable paid advisory products.
- **Use:** `extract_executive_playbook`, `build_clarity_session_funnel`, `generate_enterprise_msa`

### 6. `financial_invoice_pack`
- **What:** Generates Mauritius MRA-compliant VAT invoice PDFs, MCB Juice payment links, and financial docs.
- **Why:** Speeds up client billing and tracks real invoices/receipts in `mau.db`.
- **Use:** `generate_mra_vat_invoice_pdf`, `generate_mcb_juice_payment_link`, `create_financial_document`, `list_financial_documents`, `record_verified_payment`, `get_revenue_metrics`

### 7. `ip_packager`
- **What:** Scans local repo architecture, sanitizes codebases for white-labeling, and builds EN/FR deal rooms.
- **Why:** Converts existing client builds into resellable B2B software packages.
- **Use:** `scan_repo_architecture`, `sanitize_for_whitelabel`, `generate_deal_room`

### 8. `job_application_desk`
- **What:** Reads your real CV, writes tailored cover letters/briefs, packages ZIPs, and tracks applications.
- **Why:** Automates high-quality executive job applications with zero hallucinated credentials.
- **Use:** `generate_application_package`, `list_applications`, `update_application_status`, `package_application_zip`, `search_mauritius_job_boards`, `run_autonomous_job_hunter`

### 9. `kreol_morisien`
- **What:** Bidirectional Mauritian Kreol FTS5 dictionary (2,166 entries) and trilingual context grounder.
- **Why:** Keeps local EN/FR/Kreol copy and translations authentic.
- **Use:** `lookup_kreol`, `ground_kreol_context`, `kreol_stats`

### 10. `local_quant_lab`
- **What:** Non-custodial market/Binance spot screener, SMA backtester, position sizer, and paper-trade logger.
- **Why:** Runs quantitative research and risk guardrails locally without touching live custody.
- **Use:** `screen_market`, `backtest_sma_crossover`, `calculate_position_size`, `get_binance_portfolio`, `screen_binance_spot`, `backtest_binance_spot`, `paper_trade_log`

### 11. `micro_saas_factory`
- **What:** Writes 1-day MVP specs and scaffolds payment/API-key gating wrappers.
- **Why:** Launches narrow B2B micro-tools fast with minimal maintenance.
- **Use:** `specify_mvp`, `scaffold_gating_wrapper`

### 12. `osint`
- **What:** Zero-fabrication multi-anchor OSINT (name, phone, email, or domain) with live DNS/TLS/social checks.
- **Why:** Enriches `mau.db` contacts honestly with externalized `weights.json` scoring (`apply_weights.py`).
- **Use:** `osint_ready_stats`, `osint_single_entity`, `osint_enrich_mau_db`, `search_public_linkedin_executives`

### 13. `rapid_cashflow_hunter`
- **What:** Hunts unpaid invoices & verified `mau.db` leads, and drafts Deven-voice EN/FR outreach, 48h audits, and 14-day white-label pitches.
- **Why:** Targets fast 7-to-21 day B2B cash flow using real `mau.db` prospects and live Mauritian proof.
- **Use:** `hunt_rapid_cashflow_leads`, `draft_warm_outreach`, `package_48h_it_audit`, `customize_whitelabel_pitch`

### 14. `storefront_cro_optimizer`
- **What:** Audits WCAG button contrast, live storefront links/images, high-converting offers, and product covers.
- **Why:** Fixes conversion leaks across your Gumroad/Beacons/web storefronts.
- **Use:** `audit_button_contrast`, `audit_storefront_url`, `generate_high_converting_offer`, `render_product_cover`

### 15. `target_intelligence`
- **What:** Locks onto Mauritius targets from `mau.db` + public web/MX checks and builds 5-vector datasheets.
- **Why:** Prepares behavioral profiles and sales angles before outreach.
- **Use:** `lock_on_target`, `list_warm_leads`, `harvest_live_mauritius_companies`, `generate_5vector_osint_datasheet`, `get_client_behavioral_profile`, `run_emailosint_org_scan`

### 16. `travellounge`
- **What:** Travel Lounge Phase 1 read/cache (`mau.db`) + Phase 2 HITL-gated admin writes & media uploads.
- **Why:** Lets aiDeven monitor health, search 399 cached services locally ($0), and manage ops safely.
- **Use:** `tl_health_check`, `tl_sync_services_cache`, `tl_search_services`, `tl_get_site_settings`, `tl_get_local_audit_log`, `tl_get_bookings`, `tl_get_inquiries`, `tl_update_booking_status`, `tl_toggle_service_active`, `tl_update_service_pricing`, `tl_upload_media`, `tl_upsert_editorial_post`

### 17. `travellounge_dev`
- **What:** Safe branch-and-PR code bridge (`aideven/*` branches only, blocks `main` and secret files).
- **Why:** Lets aiDeven inspect, edit, verify (`tsc`/`build`), and push PR branches cleanly.
- **Use:** `tl_repo_status`, `tl_repo_start_branch`, `tl_repo_read_file`, `tl_repo_write_file`, `tl_repo_diff`, `tl_repo_verify`, `tl_repo_commit_and_push`

### 18. `workflow_productizer`
- **What:** Scaffolds automation blueprints, cloud iOS EAS build plans, and ROI sales copy.
- **Why:** Turns repeatable webhooks/portals into fixed-scope deliverables.
- **Use:** `scaffold_blueprint`, `generate_cloud_ios_eas_plan`, `translate_to_roi_copy`

### 19. `dpa2017_security_auditor`
- **What:** Audits corporate domains against Mauritius DPA 2017 & GDPR (HTTPS, HSTS, DMARC, SSL).
- **Why:** Produces instant security compliance findings to pitch audit retainers.
- **Use:** `audit_dpa2017_compliance`

### 20. `code_quality_guardian`
- **What:** Runs Python regression gates, secret/XSS leak scans, skill/doc drift checks, and diff constraint audits.
- **Why:** Enforces Zero Regressions and catches leaks or quality-bar suppressions automatically.
- **Use:** `run_regression_gate`, `scan_secret_and_xss_leaks`, `check_doc_and_skill_drift`, `audit_diff_constraints`

---

## Part B — Additional Newly-Registered Modules & Playbooks (Now Active in `copilot/runtime.py`)

### 21. `deep_linkedin_scraper` *(Python module)*
- **What:** Scrapes public search indices to locate executive decision-makers in Mauritius & globally.
- **Why:** Finds real C-level/director contacts for outreach without paid LinkedIn APIs.
- **Use:** `from skills.deep_linkedin_scraper.tools import search_public_linkedin_executives`

### 21. `payment_gateway` *(Python module)*
- **What:** Records verified payments and calculates real revenue metrics in SQLite.
- **Why:** Enforces zero-fabrication accounting so only real settled cash counts.
- **Use:** `from skills.payment_gateway.tools import record_verified_payment, get_revenue_metrics`

### 22. `revenue_engine` *(Python module)*
- **What:** Scores commercial opportunities and generates HTML landing pages.
- **Why:** Validates which offer to build next before spending dev time.
- **Use:** `from skills.revenue_engine.tools import score_opportunity, generate_landing_page`

### 23. `skill_installer` *(Python module)*
- **What:** Lists online skill catalogs and installs new skill packs from ZIP or URL.
- **Why:** Extends aiDeven with new modular skills on demand.
- **Use:** `from skills.skill_installer.tools import list_online_skill_catalog, install_skill_from_zip, install_skill_from_url`

### 24. `whatsapp_broadcast_engine` *(Python module)*
- **What:** Dispatches WhatsApp Business template notifications, flight alerts, and reminders.
- **Why:** Automates batched customer updates via WhatsApp Business API.
- **Use:** `from skills.whatsapp_broadcast_engine.tools import dispatch_whatsapp_template`

### 25. `agentshield-security-scanner` *(Playbook)*
- **What:** Security checklist for prompt injection, secret leakage, and permission enforcement.
- **Why:** Audits agent/code changes before shipping or exposing endpoints.
- **Use:** Read `skills/agentshield-security-scanner/SKILL.md`

### 26. `context-memory-instincts` *(Playbook)*
- **What:** Permanent operational instincts and non-negotiable engineering rules.
- **Why:** Prevents repeating past bugs across sessions.
- **Use:** Read `skills/context-memory-instincts/SKILL.md`

### 27. `ebook-sales-funnel-engine` *(Playbook)*
- **What:** Multi-channel sales funnel playbook for *LOSE WEIGHT OR STAY FAT* and *The Human Operating Manual*.
- **Why:** Drives consistent ebook conversions across social and email channels.
- **Use:** Read `skills/ebook-sales-funnel-engine/SKILL.md`

### 28. `human_operating_manual` *(Asset/Folder)*
- **What:** Holds source material/assets for *The Human Operating Manual* skill pack.
- **Why:** Keeps your flagship manual's rules/content organized under `skills/`.
- **Use:** Inspect `skills/human_operating_manual/`

### 29. `mcp-connector-suite` *(Playbook)*
- **What:** MCP server connector definitions for Chrome DevTools, PostgreSQL, and APIs.
- **Why:** Standardizes external tool wiring when needed.
- **Use:** Read `skills/mcp-connector-suite/SKILL.md`

### 30. `spec-driven-development` *(Playbook)*
- **What:** Writes clear PRDs/specs (objectives, commands, boundaries, tests) before coding.
- **Why:** Avoids wasted code by locking scope up front.
- **Use:** Read `skills/spec-driven-development/SKILL.md`

### 31. `systematic-debugging-and-triage` *(Playbook)*
- **What:** 4-phase root-cause triage and defense-in-depth bug-fixing guide.
- **Why:** Stops guesswork when debugging tricky production issues.
- **Use:** Read `skills/systematic-debugging-and-triage/SKILL.md`

### 32. `telemetry_motion_ui` *(Playbook)*
- **What:** Minimalist, telemetry-synchronized UI & motion design rules for aiDeven.
- **Why:** Keeps dashboard screens clean and data-driven instead of bloated admin templates.
- **Use:** Read `skills/telemetry_motion_ui/SKILL.md`

### 33. `tiktok-viral-video-factory` *(Playbook)*
- **What:** Generates 9:16 TikTok/Reels/Shorts scripts with hooks, overlays, and EN/FR/Kreol voiceovers.
- **Why:** Produces ready-to-shoot short-form growth content in minutes.
- **Use:** Read `skills/tiktok-viral-video-factory/SKILL.md`

### 34. `email_deliverability_shield`
- **What:** Audits email health, cleans malformed/synthetic contacts, verifies DNS MX records in batches, and blocks dead/bounced emails.
- **Why:** Protects your Gmail and SMTP sender reputation from bans caused by dead or invalid addresses.
- **Use:** `email_health_report`, `validate_recipient_email`, `batch_verify_unverified_mx`, `sanitize_dead_emails`, `list_suppressed_emails`
