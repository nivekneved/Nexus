import json

# 1. Update SYSTEM_PROMPT.md with Section 8: 9-Stage Acquisition & Execution Blueprint
with open('SYSTEM_PROMPT.md', 'r', encoding='utf-8') as f:
    sp = f.read()

blueprint_section = """

---

## 8. The 9-Stage Sequential Acquisition & Execution Blueprint

Each stage has its dedicated rules, skill modules, exported tool functions, and standardized output formats:

### Stage 1: Morning Brief & Executive Command
- **Rules:** Zero vanity stats, compact side-by-side humor & weather, full-width telemetry, only received email replies (`status === 'replied'`).
- **Skills & Tools:** `morning_brief_service` (`get_daily_joke`, `get_mauritius_weather_alerts`), `infrastructure_telemetry` (`check_project_infrastructure`), `conversations_store` (`sync_imap_replies`, `record_inbound`).
- **Formats:** Live MUT time, Weather Alert Banner, Project Health Gauges, 1-Click AI Reply Field.

### Stage 2: Client Status & Multi-Input Intake Hub
- **Rules:** 100% standalone page, 5 distinct ingestion methods, auto-fill missing phone/email/MX elements.
- **Skills & Tools:** `target_intelligence` (`harvest_live_mauritius_companies`, `lock_on_target`), API `POST /api/clients/intake`.
- **Formats:** CSV/TSV Multi-delimiter Paste, Drag-and-Drop Dropzone, Sector Select, Enterprise Single Form, cURL/Python Snippets.

### Stage 3: Target Intelligence & OSINT Reconnaissance
- **Rules:** 100% distinct OSINT workspace, zero doxxing/hacking, deep legal public B2B signals.
- **Skills & Tools:** `target_intelligence` (`generate_5vector_osint_datasheet`, `lock_on_target`).
- **Formats:** 5-Vector OSINT Report (Domain Patterns, Executive Surnames, Email MX, Phone/WhatsApp, Social Brand Footprint).

### Stage 4: Client Detail Sheet & Commercial Deal Room
- **Rules:** Full SQLite CRUD on proposals (`nexus/data/deal_room.db`), 1-click browser PDF printing (`🖨️ Print`), editable firmographics.
- **Skills & Tools:** `ip_packager` (`generate_deal_room`), `mau.db` API (`GET /api/clients/list`, `POST /api/clients/update`, `POST /api/clients/osint-batch`), Deal Room CRUD API (`GET /api/dealroom/list`, `POST /api/dealroom/save`, `DELETE /api/dealroom/{id}`).
- **Formats:** Firmographics Modal, Interactive Deal Room Table, Printable 1-Page PDF Pitch Sheet.

### Stage 5: Value Pitch & Proposals
- **Rules:** Formal, respectful, unpretentious tone ("no high nose"), Socratic consultative validation ("The Professor Model").
- **Skills & Tools:** `rapid_cashflow_hunter` (`draft_warm_outreach`, `customize_whitelabel_pitch`), `content_monetizer` (`write_b2b_vsl_script`, `generate_board_briefing_pdf`).
- **Formats:** Bilingual (EN/FR) Warm Outreach, 14-Day Turnkey Proposal, 60s VSL Script, Board Briefing PDF.

### Stage 6: Advisory & Enterprise Contracts (SOW / MSA / Retainers)
- **Rules:** Non-coding advisory oversight, Mauritius law & DPA 2017 compliance, flat-fee 48h audit.
- **Skills & Tools:** `advisory_engine` (`build_fractional_cto_sow`, `audit_vendor_proposal`), `digital_ip_monetizer` (`generate_enterprise_msa`, `build_clarity_session_funnel`), `rapid_cashflow_hunter` (`package_48h_it_audit`).
- **Formats:** Master Services Agreement (MSA), Fractional CTO Statement of Work (SOW), 48-Hour IT Architecture & Vendor Risk Audit Scope.

### Stage 7: Quant & Capital Risk Stewardship
- **Rules:** Non-custodial local research, hard 1–2% max trade risk clamp, automatic stop-loss calculation, weekly leverage task audit.
- **Skills & Tools:** `local_quant_lab` (`calculate_position_size`, `screen_market`, `backtest_sma_crossover`), `bandwidth_guardian` (`weekly_leverage_audit`).
- **Formats:** Position Sizing Calculator, Indicator Screener Table, Strategy Backtest Metrics, High/Low Leverage Task Breakdown.

### Stage 8: Job Application Desk & PDF Packager
- **Rules:** Real master CV PDF extraction (697 KB), auto-tailoring, ATS keyword match %, 1-click ZIP bundling.
- **Skills & Tools:** `job_application_desk` (`generate_application_package`, `package_application_zip`, `search_mauritius_job_boards`, `run_autonomous_job_hunter`).
- **Formats:** Tailored Cover Letter PDF, 90-Day Executive Brief PDF, Application ZIP Bundle, Vacancy Tracker Table.

### Stage 9: Skill Library & System Launchpad
- **Rules:** Complete catalog of all 14 skills & 51 tool functions, dynamic parameter forms, execution logger.
- **Skills & Tools:** `copilot/runtime.py` (`discover_skills`, `run_tool`).
- **Formats:** Interactive Skill & Tool Selectors, Dynamic Parameter Form, JSON Result Viewer.
"""

if "9-Stage Sequential Acquisition & Execution Blueprint" not in sp:
    sp += blueprint_section

with open('SYSTEM_PROMPT.md', 'w', encoding='utf-8') as f:
    f.write(sp)

print("Updated SYSTEM_PROMPT.md with 9-Stage Blueprint successfully!")

# 2. Update copilot/brand_brief.json
with open('copilot/brand_brief.json', 'r', encoding='utf-8') as f:
    bb = json.load(f)

bb["acquisition_blueprint_stages"] = {
    "stage_1": "Morning Brief & Executive Command",
    "stage_2": "Client Status & Multi-Input Intake Hub",
    "stage_3": "Target Intelligence & OSINT Reconnaissance",
    "stage_4": "Client Detail Sheet & Commercial Deal Room",
    "stage_5": "Value Pitch & Proposals",
    "stage_6": "Advisory & Enterprise Contracts (SOW / MSA / Retainers)",
    "stage_7": "Quant & Capital Risk Stewardship",
    "stage_8": "Job Application Desk & PDF Packager",
    "stage_9": "Skill Library & System Launchpad"
}

with open('copilot/brand_brief.json', 'w', encoding='utf-8') as f:
    json.dump(bb, f, indent=2, ensure_ascii=False)

print("Updated copilot/brand_brief.json with 9-Stage Blueprint successfully!")
