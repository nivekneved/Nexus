# SKILL 13: `job_application_desk` — Automated Executive Job Application & Tracker

Reads Karuna Deven Pawaray's real CV PDF (`local_ai/ingest/processed/Deven_Pawaray_-_Full_Stack_Web_Developer.pdf`), generates tailored Cover Letter PDFs and 90-Day Executive Impact Brief PDFs, dispatches real SMTP emails with all PDFs attached, and tracks every application's live status in SQLite (`nexus/data/job_applications.db`).

## Tools
1. `generate_application_package(job_title, company_name, recipient_email, job_description="", language="en", include_brief=True)` — Generates tailored email + Cover Letter PDF + optional 90-Day Executive Brief PDF and creates a tracked application record.
2. `list_applications(status="")` — Returns all tracked job applications and status counts.
3. `update_application_status(app_id, status, notes="")` — Updates an application's status (`draft`, `applied`, `replied`, `interview`, `offer`, `rejected`).
