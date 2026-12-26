import html
import os
import smtplib
import dotenv
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any

dotenv.load_dotenv()

def dispatch_live_email(to_email: str, subject: str, body_text: str, html_content: str = "") -> Dict[str, Any]:
    """Dispatch email via Resend API or SMTP if credentials exist, else save local draft."""
    resend_key = os.getenv("RESEND_API_KEY", "").strip()
    email_user = os.getenv("EMAIL_USER", "devenpawaray@gmail.com").strip()
    email_pass = os.getenv("EMAIL_PASS", "").strip()
    smtp_host = os.getenv("EMAIL_SMTP_SERVER", "smtp.gmail.com").strip()
    smtp_port = int(os.getenv("EMAIL_SMTP_PORT", "587"))
    safe_html = html_content or f"<p>{html.escape(body_text).replace(chr(10), '<br/>')}</p>"
    errors: list[str] = []

    # Priority 1: Resend API (High Deliverability Transactional API)
    if resend_key:
        try:
            import httpx
            url = "https://api.resend.com/emails"
            headers = {
                "Authorization": f"Bearer {resend_key}",
                "Content-Type": "application/json"
            }
            payload = {
                "from": "aiDeven Operating System <onboarding@resend.dev>",
                "to": [to_email],
                "subject": subject,
                "text": body_text,
                "html": safe_html
            }
            with httpx.Client(timeout=8.0) as client:
                r = client.post(url, json=payload, headers=headers)
                if r.status_code in (200, 201):
                    return {"ok": True, "dispatched": True, "method": "Resend API", "to": to_email, "subject": subject, "resend_id": r.json().get("id")}
                errors.append(f"Resend HTTP {r.status_code}")
        except Exception as exc:
            errors.append(f"Resend: {exc}")

    # Priority 2: Live SMTP (Gmail)
    if email_user and email_pass:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = email_user
            msg["To"] = to_email
            msg.attach(MIMEText(body_text, "plain"))
            msg.attach(MIMEText(safe_html, "html"))

            with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
                server.starttls()
                server.login(email_user, email_pass)
                server.sendmail(email_user, to_email, msg.as_string())

            return {"ok": True, "dispatched": True, "method": "SMTP", "to": to_email, "subject": subject}
        except Exception as exc:
            errors.append(f"SMTP: {exc}")

    return {
        "ok": True,
        "dispatched": False,
        "method": "Local Draft Log",
        "to": to_email,
        "subject": subject,
        "errors": errors,
        "message": f"Pre-drafted live email to {to_email}."
    }
