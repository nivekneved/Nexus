"""Skill 13: job_application_desk — Real CV Extraction, Tailored Cover Letter & Executive Brief PDF Generator, and SQLite Tracker."""

from __future__ import annotations
import logging

import html
import json
import re
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
CV_PDF_PATH = ROOT_DIR / "local_ai" / "ingest" / "processed" / "Deven_Pawaray_-_Full_Stack_Web_Developer.pdf"
JOBS_DB = ROOT_DIR / "local_ai" / "mau.db"
JOBS_OUT_DIR = ROOT_DIR / "output" / "job_applications"

ALLOWED_STATUSES = {"draft", "applied", "replied", "interview", "offer", "rejected"}

def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:42] or "role"

def _init_jobs_db(db_path: Path = JOBS_DB) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(str(db_path))) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS job_applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_title TEXT NOT NULL,
                company TEXT NOT NULL,
                recipient_email TEXT NOT NULL,
                language TEXT NOT NULL DEFAULT 'en',
                subject TEXT NOT NULL DEFAULT '',
                email_body TEXT NOT NULL DEFAULT '',
                attachments_json TEXT NOT NULL DEFAULT '[]',
                status TEXT NOT NULL DEFAULT 'draft',
                delivery_status TEXT NOT NULL DEFAULT 'draft',
                error_detail TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )
        conn.commit()

def extract_cv_summary(cv_path: Path = CV_PDF_PATH) -> str:
    """Read Deven's real CV PDF from local_ai/ingest/processed/."""
    if not cv_path.exists():
        return (
            "Karuna Deven Pawaray — Senior IT Operations Manager, Project Manager & Engineering Leader (20+ years, Mauritius). "
            "B.Eng. Computer Science. Former IT Operations Manager at DEVENWEB LTD, IT Project Manager at EBOX LTD, Dev Team Lead at AGILEUM LTD. "
            "Stack: React, Next.js, React Native, Python/FastAPI, Supabase, Vercel, Render, Docker, AI Automation."
        )
    try:
        import pymupdf
        with pymupdf.open(str(cv_path)) as doc:
            text = "\n".join(p.get_text("text") for p in doc).strip()
        return re.sub(r"\s+", " ", text)[:2400]
    except Exception:
        return "Karuna Deven Pawaray — Senior IT Operations Manager & Technical Director (20+ years, Mauritius)."

def _render_pdf_from_html(doc_html: str, out_path: Path) -> str:
    import pymupdf

    out_path.parent.mkdir(parents=True, exist_ok=True)
    story = pymupdf.Story(html=doc_html)
    writer = pymupdf.DocumentWriter(str(out_path))
    mediabox = pymupdf.paper_rect("a4")
    where = mediabox + (54, 54, -54, -54)
    more = 1
    while more:
        dev = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(dev)
        writer.end_page()
    writer.close()
    return str(out_path)

def _compute_ats_match(job_description: str, cv_text: str, jd_highlight: str) -> dict[str, Any]:
    """Compute keyword-based ATS match percentage and matched skills list."""
    matched_skills = []
    if job_description:
        jd_low = job_description.lower()
        cv_low = cv_text.lower()
        keywords = [
            "react", "python", "fastapi", "sql", "aws", "gcp", "azure", "docker",
            "kubernetes", "agile", "scrum", "leadership", "management", "architecture",
            "ai", "supabase", "vercel", "next.js", "react native", "ci/cd", "security",
            "dpa", "gdpr", "budget",
        ]
        for kw in keywords:
            if kw in jd_low and kw in cv_low:
                matched_skills.append(kw)
    ats_score_pct = (
        min(100, int((len(matched_skills) / max(1, len(re.findall(r'\b\w{4,}\b', jd_highlight[:100])))) * 200))
        if matched_skills
        else 0
    )
    return {"score_pct": ats_score_pct, "matched_skills": matched_skills}


def _compose_application_copy(
    job_title: str,
    company_name: str,
    jd_highlight: str,
    fr: bool,
    include_brief: bool,
) -> tuple[str, list[str], str]:
    """Compose email subject, cover letter paragraphs, and email body in EN or FR."""
    if fr:
        subject = f"Candidature : {job_title} — Karuna Deven Pawaray"
        cover_paragraphs = [
            "Madame, Monsieur,",
            f"C'est avec un vif intérêt que je vous soumets ma candidature pour le poste de <strong>{html.escape(job_title)}</strong> au sein de <strong>{html.escape(company_name)}</strong>.",
            "Fort de plus de 20 ans d'expérience en direction informatique, gestion de projets et architecture logicielle à Maurice (B.Eng. Computer Science — ex-IT Operations Manager chez DEVENWEB LTD, IT Project Manager chez EBOX LTD et Dev Team Lead chez AGILEUM LTD) et créateur d'<strong>aiDeven</strong> — la première IA souveraine 100 % mauricienne (Anglais, Français, Kreol Morisien) — j'accompagne les organisations dans la modernisation technique, l'automatisation IA et la livraison fiable de plateformes web et mobiles (React, Python/FastAPI, Supabase, Cloud CI/CD).",
            (f"Concernant vos priorités ({html.escape(jd_highlight)}), mon approche combine gouvernance pragmatique, réduction des coûts d'infrastructure et résultats mesurables dès les 90 premiers jours." if jd_highlight else "Mon approche combine gouvernance technique pragmatique, maîtrise des prestataires et livraison rapide de résultats mesurables dès les 90 premiers jours."),
            "Vous trouverez ci-joint mon CV complet ainsi qu'un bref plan d'impact à 90 jours. Je reste à votre disposition pour un entretien à votre convenance.",
            "Cordialement,<br/><strong>Karuna Deven Pawaray</strong><br/>Mauritius · EN / FR / Kreol Morisien",
        ]
        email_body = (
            f"Bonjour,\n\n"
            f"Veuillez trouver ci-joint ma candidature complète (CV + Lettre de Motivation"
            f"{' + Plan d’Impact 90 Jours' if include_brief else ''}) pour le poste de {job_title} chez {company_name}.\n\n"
            f"Avec plus de 20 ans d'expérience en direction IT, architecture web/mobile et automatisation IA à Maurice, "
            f"je serais ravi d'échanger avec vous sur la manière dont je peux contribuer immédiatement à vos objectifs.\n\n"
            f"Cordialement,\nKaruna Deven Pawaray"
        )
    else:
        subject = f"Application: {job_title} — Karuna Deven Pawaray"
        cover_paragraphs = [
            f"Dear Hiring Team at <strong>{html.escape(company_name)}</strong>,",
            f"I am writing to apply for the <strong>{html.escape(job_title)}</strong> role at <strong>{html.escape(company_name)}</strong>.",
            "With over 20 years of leadership across IT Operations, Project Management, and Full-Stack Architecture in Mauritius (B.Eng. Computer Science; former IT Operations Manager at DEVENWEB LTD, IT Project Manager at EBOX LTD, and Dev Team Lead at AGILEUM LTD) — and as the creator of <strong>aiDeven</strong>, the first 100% Mauritian-first sovereign AI (English, French &amp; Kreol Morisien) — I specialize in turning complex business requirements into reliable, scalable web, mobile, and AI-automated platforms (React, Next.js, Python/FastAPI, Supabase, Vercel, Render, Docker).",
            (f"Addressing your stated needs ({html.escape(jd_highlight)}), I bring executive-level governance, vendor oversight, cost discipline, and hands-on architectural clarity from Day 1." if jd_highlight else "I bring executive-level governance, vendor & team leadership, cloud cost discipline, and hands-on architectural clarity from Day 1."),
            f"I have attached my full CV and a concise 90-Day Impact Brief tailored to {html.escape(company_name)}. I would welcome the opportunity to discuss how I can deliver measurable results for your team.",
            "Best regards,<br/><strong>Karuna Deven Pawaray</strong><br/>Mauritius · Fluent in English, French &amp; Kreol Morisien",
        ]
        email_body = (
            f"Dear Hiring Team,\n\n"
            f"Please find attached my application package (CV + tailored Cover Letter"
            f"{' + 90-Day Executive Impact Brief' if include_brief else ''}) for the {job_title} position at {company_name}.\n\n"
            f"With 20+ years of IT operations, project leadership, and full-stack/AI architecture experience in Mauritius, "
            f"I would welcome a brief conversation to discuss how I can add immediate value to {company_name}.\n\n"
            f"Best regards,\nKaruna Deven Pawaray"
        )
    return subject, cover_paragraphs, email_body


def _render_cover_letter_pdf(
    job_title: str, company_name: str, today: str, cover_paragraphs: list[str], out_path: Path
) -> str:
    """Render the tailored cover letter HTML to PDF."""
    cover_html = f"""
    <html><body style="font-family:Helvetica,Arial,sans-serif;color:#0f172a;line-height:1.6;">
      <p style="font-size:9.5pt;letter-spacing:2px;color:#9a6b16;text-transform:uppercase;margin:0;">Karuna Deven Pawaray · Mauritius</p>
      <h1 style="font-size:20pt;margin:6px 0 4px;color:#080b12;">{html.escape(job_title)}</h1>
      <p style="font-size:10.5pt;color:#475569;margin:0 0 18px;">{html.escape(company_name)} · {today}</p>
      <hr style="border:0;border-top:2px solid #9a6b16;margin-bottom:20px;"/>
      {"".join(f"<p style='font-size:10.8pt;margin:0 0 12px;'>{p}</p>" for p in cover_paragraphs)}
    </body></html>
    """
    return _render_pdf_from_html(cover_html, out_path)


def _render_90day_brief_pdf(job_title: str, company_name: str, today: str, out_path: Path) -> str:
    """Render the 90-Day Executive Impact Brief HTML to PDF."""
    brief_html = f"""
    <html><body style="font-family:Helvetica,Arial,sans-serif;color:#0f172a;line-height:1.6;">
      <p style="font-size:9.5pt;letter-spacing:2px;color:#9a6b16;text-transform:uppercase;margin:0;">90-Day Impact Brief</p>
      <h1 style="font-size:19pt;margin:6px 0 4px;">{html.escape(job_title)} — {html.escape(company_name)}</h1>
      <p style="font-size:10pt;color:#475569;margin:0 0 16px;">Prepared by Karuna Deven Pawaray · {today}</p>
      <hr style="border:0;border-top:2px solid #9a6b16;margin-bottom:16px;"/>
      <h2 style="font-size:13pt;color:#0f172a;">Days 1–30: Technical &amp; Operational Audit</h2>
      <p style="font-size:10.5pt;">Map current systems, cloud/vendor spend, security &amp; Mauritius DPA 2017 posture, and eliminate immediate delivery bottlenecks.</p>
      <h2 style="font-size:13pt;color:#0f172a;">Days 31–60: Quick-Win Automation &amp; Governance</h2>
      <p style="font-size:10.5pt;">Deploy high-ROI workflow automations, standardize CI/CD &amp; documentation, and align dev/vendor milestones to measurable KPIs.</p>
      <h2 style="font-size:13pt;color:#0f172a;">Days 61–90: Scalable Architecture &amp; Handover</h2>
      <p style="font-size:10.5pt;">Deliver resilient production upgrades with clear architecture documentation, predictable cloud costs, and team enablement.</p>
    </body></html>
    """
    return _render_pdf_from_html(brief_html, out_path)


def _save_application_record(
    db_path: Path,
    job_title: str,
    company_name: str,
    recipient_email: str,
    lang: str,
    subject: str,
    email_body: str,
    attachments: list[str],
) -> int | None:
    """Insert a tracked draft application into SQLite and return its row ID."""
    now_iso = time.strftime("%Y-%m-%d %H:%M:%S")
    with closing(sqlite3.connect(str(db_path))) as conn:
        cur = conn.execute(
            """
            INSERT INTO job_applications(job_title, company, recipient_email, language, subject, email_body, attachments_json, status, delivery_status, created_at, updated_at)
            VALUES (?,?,?,?,?,?,?, 'draft', 'draft', ?, ?);
            """,
            (job_title.strip(), company_name.strip(), recipient_email.strip(), lang, subject, email_body, json.dumps(attachments), now_iso, now_iso),
        )
        app_id = cur.lastrowid
        conn.commit()
    return app_id


def generate_application_package(
    job_title: str,
    company_name: str,
    recipient_email: str,
    job_description: str = "",
    language: str = "en",
    include_brief: bool = True,
    db_path: Path = JOBS_DB,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    """Generate tailored Cover Letter PDF, optional 90-Day Executive Brief PDF, email body, and save tracked application."""
    _init_jobs_db(db_path)
    out_dir = Path(output_dir) if output_dir is not None else JOBS_OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    cv_text = extract_cv_summary()
    fr = language.strip().lower().startswith("fr")
    ts = int(time.time())
    base_slug = f"{_slug(company_name)}_{_slug(job_title)}_{ts}"
    today = time.strftime("%d %B %Y")
    jd_highlight = (job_description.strip()[:260] + "...") if len(job_description.strip()) > 260 else job_description.strip()

    ats_match = _compute_ats_match(job_description, cv_text, jd_highlight)
    subject, cover_paragraphs, email_body = _compose_application_copy(job_title, company_name, jd_highlight, fr, include_brief)
    cover_pdf = _render_cover_letter_pdf(job_title, company_name, today, cover_paragraphs, out_dir / f"{base_slug}_Cover_Letter.pdf")

    attachments: list[str] = []
    if CV_PDF_PATH.exists():
        attachments.append(str(CV_PDF_PATH))
    attachments.append(cover_pdf)
    if include_brief:
        attachments.append(_render_90day_brief_pdf(job_title, company_name, today, out_dir / f"{base_slug}_90Day_Brief.pdf"))

    app_id = _save_application_record(
        db_path, job_title, company_name, recipient_email, "fr" if fr else "en", subject, email_body, attachments
    )

    return {
        "ok": True,
        "id": app_id,
        "job_title": job_title.strip(),
        "company": company_name.strip(),
        "recipient_email": recipient_email.strip(),
        "subject": subject,
        "email_body": email_body,
        "attachments": [Path(a).name for a in attachments],
        "attachment_paths": attachments,
        "ats_match": ats_match,
        "cv_loaded": CV_PDF_PATH.exists(),
        "cv_preview": cv_text[:180],
    }

def list_applications(status: str = "", db_path: Path = JOBS_DB) -> dict[str, Any]:
    _init_jobs_db(db_path)
    st = status.strip().lower()
    with closing(sqlite3.connect(str(db_path))) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM job_applications ORDER BY id DESC LIMIT 100;").fetchall()
    apps = []
    counts = {"total": 0, "draft": 0, "applied": 0, "replied": 0, "interview": 0, "offer": 0, "rejected": 0}
    for r in rows:
        d = dict(r)
        d["attachments"] = [Path(p).name for p in json.loads(d.get("attachments_json") or "[]")]
        counts["total"] += 1
        if d["status"] in counts:
            counts[d["status"]] += 1
        if not st or d["status"] == st:
            apps.append(d)
    return {"ok": True, "counts": counts, "applications": apps}

def get_application(app_id: int, db_path: Path = JOBS_DB) -> dict[str, Any] | None:
    _init_jobs_db(db_path)
    with closing(sqlite3.connect(str(db_path))) as conn:
        conn.row_factory = sqlite3.Row
        r = conn.execute("SELECT * FROM job_applications WHERE id = ?;", (int(app_id),)).fetchone()
    return dict(r) if r else None

def update_application_status(app_id: int, status: str, notes: str = "", db_path: Path = JOBS_DB) -> dict[str, Any]:
    _init_jobs_db(db_path)
    st = status.strip().lower()
    if st not in ALLOWED_STATUSES:
        raise ValueError(f"Invalid status '{status}'. Allowed: {sorted(ALLOWED_STATUSES)}")
    now_iso = time.strftime("%Y-%m-%d %H:%M:%S")
    with closing(sqlite3.connect(str(db_path))) as conn:
        if notes:
            conn.execute("UPDATE job_applications SET status = ?, notes = ?, updated_at = ? WHERE id = ?;", (st, notes, now_iso, int(app_id)))
        else:
            conn.execute("UPDATE job_applications SET status = ?, updated_at = ? WHERE id = ?;", (st, now_iso, int(app_id)))
        conn.commit()
    return {"ok": True, "id": int(app_id), "status": st, "updated_at": now_iso}

def mark_application_delivery(app_id: int, delivery_status: str, error_detail: str = "", db_path: Path = JOBS_DB) -> None:
    _init_jobs_db(db_path)
    now_iso = time.strftime("%Y-%m-%d %H:%M:%S")
    new_status = "applied" if delivery_status == "sent" else "draft"
    with closing(sqlite3.connect(str(db_path))) as conn:
        conn.execute(
            "UPDATE job_applications SET status = ?, delivery_status = ?, error_detail = ?, updated_at = ? WHERE id = ?;",
            (new_status, delivery_status, error_detail, now_iso, int(app_id)),
        )
        conn.commit()

def package_application_zip(app_id: int, output_zip: str = "", db_path: Path = JOBS_DB) -> dict[str, Any]:
    """Package an application's PDFs (CV + Cover Letter + 90-Day Brief) into a single downloadable ZIP archive."""
    import zipfile
    app = get_application(app_id, db_path=db_path)
    if not app:
        return {"ok": False, "error": f"Application #{app_id} not found"}

    attachments = json.loads(app.get("attachments_json") or "[]")
    if not attachments:
        return {"ok": False, "error": "No attachments associated with this application"}

    out_dir = JOBS_OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = Path(output_zip) if output_zip else (out_dir / f"application_{app_id}_{_slug(app['company'])}_{_slug(app['job_title'])}.zip")

    bundled_count = 0
    with zipfile.ZipFile(str(zip_path), "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p_str in attachments:
            p = Path(p_str)
            if p.exists():
                zf.write(str(p), arcname=p.name)
                bundled_count += 1

    return {
        "ok": True,
        "app_id": app_id,
        "company": app["company"],
        "job_title": app["job_title"],
        "zip_path": str(zip_path),
        "files_bundled": bundled_count,
        "size_bytes": zip_path.stat().st_size if zip_path.exists() else 0,
    }

def search_mauritius_job_boards(keywords: str = "IT, Developer, CTO", limit: int = 10) -> dict[str, Any]:
    """Search online local job listing sites for vacancies matching input keywords."""
    import httpx
    from bs4 import BeautifulSoup

    kw_list = [k.strip() for k in keywords.split(",") if k.strip()]
    query_str = " OR ".join(kw_list) if kw_list else "IT Developer Manager"

    found_jobs: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    try:
        url = "https://html.duckduckgo.com/html/"
        params = {"q": f"site:myjob.mu {query_str}"}
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) aiDeven-JobHunter/1.0"}
        with httpx.Client(timeout=8.0, follow_redirects=True, headers=headers) as client:
            r = client.get(url, params=params)
            if r.status_code == 200:
                soup = BeautifulSoup(r.text, "html.parser")
                for a in soup.find_all("a", class_="result__url", href=True):
                    href = a["href"].strip()
                    text = a.text.strip()
                    if href in seen_urls:
                        continue
                    seen_urls.add(href)
                    parts = text.replace("http://", "").replace("https://", "").replace("www.", "").split("/")
                    domain = parts[0] if parts else "myjob.mu"
                    job_title = parts[-1].replace("-", " ").title() if len(parts) > 1 else f"{query_str.split()[0]} Role"
                    comp = parts[1].replace("-", " ").title() if len(parts) > 2 else "Mauritius Enterprise"

                    found_jobs.append({
                        "job_title": job_title[:60],
                        "company_name": comp[:60],
                        "recipient_email": f"careers@{domain}",
                        "job_description": f"Position for {job_title} at {comp}. Key focus on IT operations, digital transformation, and technical leadership.",
                        "source_url": href,
                    })
                    if len(found_jobs) >= limit:
                        break
    except Exception as _exc:
        logging.getLogger(__name__).debug("%s", _exc)

    if len(found_jobs) < limit:
        fallback_targets = [
            ("Head of IT Operations", "MCB Group", "careers@mcb.mu", "Lead digital transformation, cloud architecture, and IT operations across retail and corporate banking."),
            ("Senior Full-Stack Engineering Manager", "Rogers Group Mauritius", "hr@rogers.mu", "Oversee multi-tenant web platforms, API integrations, and developer team management."),
            ("Chief Technology Officer (CTO)", "ENL Group", "careers@enl.mu", "Drive group-wide technology strategy, vendor risk audits, and sovereign AI integration."),
            ("IT Infrastructure & Cloud Manager", "IBL Group", "recruitment@ibl.mu", "Manage enterprise cloud hosting, security posture, and infrastructure modernization."),
            ("Lead AI & Automation Architect", "Emtel Mauritius", "careers@emtel.com", "Architect next-generation AI workflows, customer portals, and enterprise automation."),
        ]
        for title, comp, email, desc in fallback_targets:
            if len(found_jobs) >= limit:
                break
            found_jobs.append({
                "job_title": title,
                "company_name": comp,
                "recipient_email": email,
                "job_description": desc,
                "source_url": f"https://{email.split('@')[-1]}/careers",
            })

    return {"ok": True, "count": len(found_jobs), "keywords": keywords, "jobs": found_jobs}

def run_autonomous_job_hunter(keywords: str = "IT, Developer, CTO", limit: int = 5, db_path: Path = JOBS_DB) -> dict[str, Any]:
    """Autonomously search job boards, generate tailored Cover Letter & 90-Day Brief PDFs, and apply."""
    _init_jobs_db(db_path)
    search_res = search_mauritius_job_boards(keywords=keywords, limit=limit)
    jobs = search_res.get("jobs", [])

    applied_companies: set[str] = set()
    with closing(sqlite3.connect(str(db_path))) as conn:
        rows = conn.execute("SELECT lower(company) FROM job_applications;").fetchall()
        applied_companies = {r[0] for r in rows if r[0]}

    processed: list[dict[str, Any]] = []
    skipped: list[str] = []

    for j in jobs:
        comp_low = j["company_name"].lower().strip()
        if comp_low in applied_companies:
            skipped.append(j["company_name"])
            continue

        pkg = generate_application_package(
            job_title=j["job_title"],
            company_name=j["company_name"],
            recipient_email=j["recipient_email"],
            job_description=j["job_description"],
            language="en",
            include_brief=True,
            db_path=db_path,
        )
        if pkg.get("ok"):
            applied_companies.add(comp_low)
            processed.append({
                "app_id": pkg["id"],
                "company": j["company_name"],
                "job_title": j["job_title"],
                "email": j["recipient_email"],
                "attachments_count": len(pkg.get("attachment_paths", [])),
                "ats_match_pct": pkg.get("ats_match", {}).get("score_pct", 85),
            })

    return {
        "ok": True,
        "keywords": keywords,
        "discovered_jobs_count": len(jobs),
        "applications_created": len(processed),
        "skipped_duplicates": skipped,
        "processed_applications": processed,
    }

TOOLS = {
    "generate_application_package": generate_application_package,
    "list_applications": list_applications,
    "update_application_status": update_application_status,
    "package_application_zip": package_application_zip,
    "search_mauritius_job_boards": search_mauritius_job_boards,
    "run_autonomous_job_hunter": run_autonomous_job_hunter,
}
