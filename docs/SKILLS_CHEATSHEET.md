# aiDeven Skills Cheatsheet (All 21 Skills)

> Compact 3-line quick reference (**What / Why / Use**) for switching cleanly between projects.  
> Invoke registered skills via `run_tool("<skill>", "<tool>", ...)` or `POST /api/copilot/run/<skill>/<tool>`.

---

## Category 1 — Revenue, Clients & Growth (8 Skills)

### 3. `content_studio`
- **What:** Manages brand brief, viral hooks, 0–100 post grading, 5-day repurposing, and 9:16 storyboards.
- **Why:** Keeps daily marketing output consistent without cloud copywriting tools.
- **Use:** `get_or_update_brand_brief`, `generate_viral_hooks`, `write_and_grade_post`, `repurpose_content`, `create_video_storyboard`

### 4. `digital_ip_monetizer`
- **What:** Extracts executive playbooks, builds 90-min clarity funnels, and drafts enterprise MSAs.
- **Why:** Packages your know-how into repeatable paid advisory products.
- **Use:** `extract_executive_playbook`, `build_clarity_session_funnel`, `generate_enterprise_msa`

### 5. `ebook-sales-funnel-engine` *(Playbook)*
- **What:** Multi-channel sales funnel playbook for *LOSE WEIGHT OR STAY FAT* and *The Human Operating Manual*.
- **Why:** Drives consistent ebook conversions across social and email channels.
- **Use:** `get_playbook_guide`

### 6. `financial_invoice_pack`
- **What:** Generates Mauritius MRA-compliant VAT invoice PDFs, MCB Juice payment links, and financial docs.
- **Why:** Speeds up client billing and tracks real invoices/receipts in `mau.db`.
- **Use:** `generate_mra_vat_invoice_pdf`, `generate_mcb_juice_payment_link`, `create_financial_document`, `list_financial_documents`, `update_financial_document`, `delete_financial_document`, `record_verified_payment`, `get_revenue_metrics`

### 7. `payment_gateway`
- **What:** Records verified payments and calculates real revenue metrics in SQLite.
- **Why:** Enforces zero-fabrication accounting so only real settled cash counts.
- **Use:** `record_verified_payment`, `get_revenue_metrics`

### 8. `rapid_cashflow_hunter`
- **What:** Hunts unpaid invoices & verified `mau.db` leads, and drafts Deven-voice EN/FR outreach and 48h audits.
- **Why:** Targets fast 7-to-21 day B2B cash flow using real `mau.db` prospects and live Mauritian proof.
- **Use:** `hunt_rapid_cashflow_leads`, `draft_warm_outreach`, `package_48h_it_audit`, `customize_whitelabel_pitch`

### 9. `revenue_engine`
- **What:** Scores commercial opportunities and generates HTML landing pages.
- **Why:** Validates which offer to build next before spending dev time.
- **Use:** `score_opportunity`, `generate_landing_page`

### 10. `tiktok-viral-video-factory` *(Playbook)*
- **What:** Generates 9:16 TikTok/Reels/Shorts scripts with hooks, overlays, and EN/FR/Kreol voiceovers.
- **Why:** Produces ready-to-shoot short-form growth content in minutes.
- **Use:** `get_playbook_guide`

---

## Category 2 — Intelligence, OSINT & Ops (7 Skills)

### 11. `deep_linkedin_scraper`
- **What:** Scrapes public search indices to locate executive decision-makers in Mauritius & globally.
- **Why:** Finds real C-level/director contacts for outreach without paid LinkedIn APIs.
- **Use:** `search_public_linkedin_executives`

### 12. `job_application_desk`
- **What:** Reads your real CV, writes tailored cover letters/briefs, packages ZIPs, and tracks applications.
- **Why:** Automates high-quality executive job applications with zero hallucinated credentials.
- **Use:** `generate_application_package`, `list_applications`, `update_application_status`, `package_application_zip`, `search_mauritius_job_boards`, `run_autonomous_job_hunter`

### 13. `local_quant_lab`
- **What:** Non-custodial market/Binance spot screener, SMA backtester, position sizer, and paper-trade logger.
- **Why:** Runs quantitative research and risk guardrails locally without touching live custody.
- **Use:** `screen_market`, `backtest_sma_crossover`, `calculate_position_size`, `get_binance_portfolio`, `screen_binance_spot`, `backtest_binance_spot`, `paper_trade_log`

### 14. `osint`
- **What:** Zero-fabrication multi-anchor OSINT (name, phone, email, or domain) with live DNS/TLS/social checks.
- **Why:** Enriches `mau.db` contacts honestly with externalized `weights.json` scoring (`apply_weights.py`).
- **Use:** `osint_ready_stats`, `osint_single_entity`, `osint_enrich_mau_db`, `search_public_linkedin_executives`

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

---

## Category 3 — Security, Quality & Core Infrastructure (6 Skills)

### 1. `bandwidth_guardian`
- **What:** Monitors all products & client sites (`products_catalog` + `client_sites`) and logs alerts if any go offline.
- **Why:** Catches downtime across your entire product portfolio immediately before customers notice.
- **Use:** `monitor_products_uptime`, `get_offline_products`, `check_commitments`, `check_time_block`, `weekly_leverage_audit`

### 2. `code_quality_guardian`
- **What:** Runs Python regression gates, secret/XSS leak scans, skill/doc drift checks, and UI/UX standards audits.
- **Why:** Enforces Zero Regressions and catches leaks or UI/UX violations automatically.
- **Use:** `run_regression_gate`, `scan_secret_and_xss_leaks`, `check_doc_and_skill_drift`, `audit_diff_constraints`, `audit_ui_ux_standards`, `audit_html_js_integrity`

### 18. `dpa2017_security_auditor`
- **What:** Audits corporate domains against Mauritius DPA 2017 & GDPR (HTTPS, HSTS, DMARC, SSL).
- **Why:** Produces instant security compliance findings to pitch audit retainers.
- **Use:** `audit_dpa2017_compliance`

### 19. `email_deliverability_shield`
- **What:** Audits email health, cleans malformed/synthetic contacts, verifies DNS MX records in batches, and blocks dead/bounced emails.
- **Why:** Protects your Gmail and SMTP sender reputation from bans caused by dead or invalid addresses.
- **Use:** `email_health_report`, `validate_recipient_email`, `batch_verify_unverified_mx`, `sanitize_dead_emails`, `list_suppressed_emails`

### 20. `human_operating_manual`
- **What:** Holds source material/assets for *The Human Operating Manual* skill pack.
- **Why:** Keeps your flagship manual's rules/content organized under `skills/`.
- **Use:** `get_playbook_guide`

### 21. `kreol_morisien`
- **What:** Bidirectional Mauritian Kreol FTS5 dictionary (2,166 entries) and trilingual context grounder.
- **Why:** Keeps local EN/FR/Kreol copy and translations authentic.
- **Use:** `lookup_kreol`, `ground_kreol_context`, `kreol_stats`
