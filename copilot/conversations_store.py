"""
aiDeven Client Conversations Ledger & Live IMAP Reply Sync
----------------------------------------------------------
SQLite-backed conversation history per contacted client:
  - Tracks every outbound email (who sent it, EN/FR, delivery status, exact timestamp, SMTP receipt/error)
  - Syncs real inbound client replies from IMAP inbox matched by contacted email address
  - Deduplicates replies via RFC822 Message-ID
"""

from __future__ import annotations
import logging

import email
import imaplib
import json
import os
import re
import sqlite3
import time
from contextlib import closing
from email.header import decode_header
from email.utils import parseaddr
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CONV_DB = ROOT_DIR / "local_ai" / "mau.db"

def append_executive_footer(body: str, lang: str = "en") -> str:
    """Append aiDeven local AI signature (WhatsApp + Email) and Mauritius DPA 2017 / GDPR legal disclaimer to every outbound email (idempotent)."""
    txt = (body or "").strip()
    if "Mauritius Data Protection Act 2017" in txt or "Data Protection Act 2017 (Maurice)" in txt:
        return txt

    founder = (os.getenv("FOUNDER_NAME") or "Karuna Deven Pawaray").strip()
    email_addr = (os.getenv("EMAIL_USER") or os.getenv("EMAIL_ACCOUNT") or "devenpawaray@gmail.com").strip()
    wa_num = (os.getenv("USER_PHONE_NUMBER") or os.getenv("FOUNDER_WHATSAPP") or "+23058169420").strip()

    if str(lang).lower().startswith("fr"):
        footer = (
            f"\n\n---\n"
            f"Envoyé via aiDeven — La Première IA Souveraine 100 % Mauricienne (EN · FR · Kreol Morisien), créée à Maurice par {founder}\n"
            f"Contact direct : Email {email_addr} | WhatsApp {wa_num}\n\n"
            f"MENTION LÉGALE & CONFIDENTIALITÉ : Ce message est une communication professionnelle B2B strictement informative "
            f"basée uniquement sur des données publiques d'entreprise et ne constitue ni un avis juridique/financier contraignant "
            f"ni un engagement contractuel. Aucune responsabilité ne saurait être engagée quant à son contenu. "
            f"Conformément au Data Protection Act 2017 (Maurice) et au RGPD, répondez simplement « STOP » pour ne plus recevoir de messages — "
            f"votre adresse sera immédiatement retirée."
        )
    else:
        footer = (
            f"\n\n---\n"
            f"Sent via aiDeven — The First 100% Mauritian-First Sovereign AI (EN · FR · Kreol Morisien), created in Mauritius by {founder}\n"
            f"Direct Contact: Email {email_addr} | WhatsApp {wa_num}\n\n"
            f"LEGAL & COMPLIANCE DISCLAIMER: This message is a one-to-one B2B professional communication based solely on "
            f"publicly available business information. Any technical or strategic observations are provided for informational "
            f"purposes only without warranty and do not constitute legal, financial, or binding contractual advice; the sender "
            f"disclaims all liability arising from reliance thereon. In accordance with the Mauritius Data Protection Act 2017 "
            f"and GDPR, reply 'STOP' or 'UNSUBSCRIBE' at any time for immediate permanent removal."
        )
    return txt + footer

SPAM_PATTERNS = [
    r"noreply@", r"no-reply@", r"mailer-daemon@", r"donotreply@",
    r"notifications@", r"newsletter@", r"updates@", r"marketing@",
    r"promotions@", r"bounce@", r"support@facebook", r"notification@",
    r"jobalerts-noreply@", r"news@", r"info@twitter", r"info@linkedin",
    r"digest-noreply@", r"verify@", r"confirm@"
]

def _is_spam_or_bulk_email(msg: Any, sender_addr: str) -> bool:
    sender_l = sender_addr.lower()
    for pat in SPAM_PATTERNS:
        if re.search(pat, sender_l):
            return True
    precedence = str(msg.get("Precedence", "")).lower()
    if precedence in ("bulk", "list", "junk"):
        return True
    auto_sub = str(msg.get("Auto-Submitted", "")).lower()
    if auto_sub and auto_sub != "no":
        return True
    x_spam = str(msg.get("X-Spam-Flag", "")).upper()
    if "YES" in x_spam:
        return True
    return False

class ConversationsStore:
    def __init__(self, db_path: Path = DEFAULT_CONV_DB) -> None:
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(str(self.db_path))) as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS threads (
                    client_email TEXT PRIMARY KEY,
                    company TEXT NOT NULL DEFAULT '',
                    contact_name TEXT NOT NULL DEFAULT 'Director',
                    status TEXT NOT NULL DEFAULT 'sent',
                    last_activity_ts REAL NOT NULL DEFAULT 0,
                    last_preview TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    client_email TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    sender_label TEXT NOT NULL,
                    subject TEXT NOT NULL DEFAULT '',
                    body TEXT NOT NULL DEFAULT '',
                    lang TEXT NOT NULL DEFAULT 'en',
                    delivery_status TEXT NOT NULL DEFAULT 'sent',
                    error_detail TEXT NOT NULL DEFAULT '',
                    campaign_reason TEXT NOT NULL DEFAULT 'general_outreach',
                    message_id TEXT UNIQUE,
                    ts REAL NOT NULL,
                    iso_time TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_messages_email ON messages(client_email, ts);
                """
            )
            cols = {r[1] for r in conn.execute("PRAGMA table_info(messages);").fetchall()}
            if "campaign_reason" not in cols:
                conn.execute("ALTER TABLE messages ADD COLUMN campaign_reason TEXT NOT NULL DEFAULT 'general_outreach';")
            conn.commit()

    def record_outbound(
        self,
        client_email: str,
        company: str,
        contact_name: str,
        sender_label: str,
        subject: str,
        body: str,
        lang: str = "en",
        delivery_status: str = "sent",
        error_detail: str = "",
        campaign_reason: str = "48h_audit",
    ) -> dict[str, Any]:
        addr = client_email.strip().lower()
        now = time.time()
        iso = time.strftime("%Y-%m-%d %H:%M:%S")
        preview = (body or subject).replace("\n", " ").strip()[:140]
        thread_status = "sent" if delivery_status == "sent" else "failed"

        with closing(sqlite3.connect(str(self.db_path))) as conn:
            conn.execute(
                """
                INSERT INTO threads(client_email, company, contact_name, status, last_activity_ts, last_preview)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(client_email) DO UPDATE SET
                    company = CASE WHEN excluded.company <> '' THEN excluded.company ELSE threads.company END,
                    contact_name = CASE WHEN excluded.contact_name <> '' THEN excluded.contact_name ELSE threads.contact_name END,
                    status = CASE WHEN threads.status = 'won' THEN 'won' ELSE excluded.status END,
                    last_activity_ts = excluded.last_activity_ts,
                    last_preview = excluded.last_preview;
                """,
                (addr, company or addr, contact_name or "Director", thread_status, now, preview),
            )
            cur = conn.execute(
                """
                INSERT INTO messages(client_email, direction, sender_label, subject, body, lang, delivery_status, error_detail, campaign_reason, ts, iso_time)
                VALUES (?, 'outbound', ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (addr, sender_label, subject, body, lang, delivery_status, error_detail, campaign_reason, now, iso),
            )
            msg_id = cur.lastrowid
            conn.commit()

        return {
            "id": msg_id,
            "client_email": addr,
            "company": company or addr,
            "direction": "outbound",
            "sender_label": sender_label,
            "subject": subject,
            "body": body,
            "lang": lang,
            "campaign_reason": campaign_reason,
            "delivery_status": delivery_status,
            "error_detail": error_detail,
            "iso_time": iso,
        }

    def check_duplicate_outreach(
        self,
        client_email: str,
        campaign_reason: str = "48h_audit",
        subject: str = "",
    ) -> dict[str, Any]:
        """Check if this exact person has already been emailed (even if archived) and for what reason."""
        addr = client_email.strip().lower()
        reason_l = (campaign_reason or "general_outreach").strip().lower()
        subj_l = (subject or "").strip().lower()

        with closing(sqlite3.connect(str(self.db_path))) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT subject, campaign_reason, iso_time, delivery_status
                FROM messages
                WHERE client_email = ? AND direction = 'outbound' AND delivery_status = 'sent'
                ORDER BY ts DESC;
                """,
                (addr,),
            ).fetchall()

        history = [dict(r) for r in rows]
        prior_reasons = sorted({h["campaign_reason"] for h in history if h.get("campaign_reason")})
        same_reason = next((h for h in history if (h.get("campaign_reason") or "").lower() == reason_l), None)
        same_subject = next((h for h in history if subj_l and (h.get("subject") or "").strip().lower() == subj_l), None)

        if same_reason or same_subject:
            hit = same_reason or same_subject
            return {
                "blocked": True,
                "already_contacted": True,
                "prior_reasons": prior_reasons,
                "matched_reason": hit.get("campaign_reason"),
                "matched_subject": hit.get("subject"),
                "matched_date": hit.get("iso_time"),
                "message": (
                    f"ALREADY APPROACHED: We already sent '{hit.get('campaign_reason')}' to {addr} "
                    f"on {hit.get('iso_time')} (Subject: '{hit.get('subject')}'). "
                    f"Switch to a different reason/offer or reply inside their existing thread."
                ),
            }
        return {
            "blocked": False,
            "already_contacted": len(history) > 0,
            "prior_reasons": prior_reasons,
            "message": f"Previously contacted for: {', '.join(prior_reasons)}" if prior_reasons else "Fresh prospect — never approached.",
        }

    def record_inbound(
        self,
        client_email: str,
        sender_label: str,
        subject: str,
        body: str,
        message_id: str | None = None,
    ) -> bool:
        addr = client_email.strip().lower()
        now = time.time()
        iso = time.strftime("%Y-%m-%d %H:%M:%S")
        preview = (body or subject).replace("\n", " ").strip()[:140]

        with closing(sqlite3.connect(str(self.db_path))) as conn:
            if message_id:
                exists = conn.execute("SELECT 1 FROM messages WHERE message_id = ?;", (message_id,)).fetchone()
                if exists:
                    return False
            conn.execute(
                """
                INSERT INTO threads(client_email, company, contact_name, status, last_activity_ts, last_preview)
                VALUES (?, ?, ?, 'replied', ?, ?)
                ON CONFLICT(client_email) DO UPDATE SET
                    status = CASE WHEN threads.status = 'won' THEN 'won' ELSE 'replied' END,
                    last_activity_ts = excluded.last_activity_ts,
                    last_preview = excluded.last_preview;
                """,
                (addr, addr, sender_label or addr, now, preview),
            )
            conn.execute(
                """
                INSERT INTO messages(client_email, direction, sender_label, subject, body, lang, delivery_status, error_detail, message_id, ts, iso_time)
                VALUES (?, 'inbound', ?, ?, ?, '', 'received', '', ?, ?, ?);
                """,
                (addr, sender_label or addr, subject, body, message_id, now, iso),
            )
            conn.commit()
        return True

    def list_threads(self, query: str = "", status: str = "", include_archived: bool = False) -> list[dict[str, Any]]:
        q = query.strip().lower()
        st = status.strip().lower()
        with closing(sqlite3.connect(str(self.db_path))) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT t.*,
                       (SELECT count(*) FROM messages m WHERE m.client_email = t.client_email) AS msg_count,
                       (SELECT count(*) FROM messages m WHERE m.client_email = t.client_email AND m.direction = 'inbound') AS reply_count,
                       (SELECT group_concat(DISTINCT m.campaign_reason) FROM messages m WHERE m.client_email = t.client_email AND m.direction = 'outbound' AND m.delivery_status = 'sent') AS approached_for
                FROM threads t
                ORDER BY t.last_activity_ts DESC
                LIMIT 150;
                """
            ).fetchall()
        out = []
        for r in rows:
            item = dict(r)
            if not include_archived and not st and item["status"].lower() == "archived":
                continue
            if st and item["status"].lower() != st:
                continue
            if q and q not in item["company"].lower() and q not in item["client_email"].lower() and q not in item["last_preview"].lower():
                continue
            item["last_time"] = time.strftime("%Y-%m-%d %H:%M", time.localtime(item["last_activity_ts"])) if item["last_activity_ts"] else ""
            out.append(item)
        return out

    def archive_many(self, client_emails: list[str]) -> dict[str, Any]:
        clean = [e.strip().lower() for e in client_emails if e and e.strip()]
        if not clean:
            return {"ok": True, "archived_count": 0}
        with closing(sqlite3.connect(str(self.db_path))) as conn:
            placeholders = ",".join("?" for _ in clean)
            cur = conn.execute(f"UPDATE threads SET status = 'archived' WHERE client_email IN ({placeholders});", clean)
            conn.commit()
            n = cur.rowcount
        return {"ok": True, "archived_count": n, "emails": clean}

    def get_thread(self, client_email: str) -> dict[str, Any]:
        addr = client_email.strip().lower()
        with closing(sqlite3.connect(str(self.db_path))) as conn:
            conn.row_factory = sqlite3.Row
            t = conn.execute("SELECT * FROM threads WHERE client_email = ?;", (addr,)).fetchone()
            msgs = conn.execute(
                "SELECT * FROM messages WHERE client_email = ? ORDER BY ts ASC, id ASC;",
                (addr,),
            ).fetchall()
        return {
            "ok": True,
            "thread": dict(t) if t else {"client_email": addr, "company": addr, "contact_name": "Director", "status": "new"},
            "messages": [dict(m) for m in msgs],
        }

    def update_status(self, client_email: str, status: str) -> dict[str, Any]:
        allowed = {"sent", "replied", "follow_up", "won", "archived"}
        st = status.strip().lower()
        if st not in allowed:
            raise ValueError(f"Invalid status '{status}'. Allowed: {sorted(allowed)}")
        addr = client_email.strip().lower()
        with closing(sqlite3.connect(str(self.db_path))) as conn:
            conn.execute("UPDATE threads SET status = ? WHERE client_email = ?;", (st, addr))
            conn.commit()
        return {"ok": True, "client_email": addr, "status": st}

    def sync_imap_replies(self, max_check: int = 50) -> dict[str, Any]:
        """Check IMAP inboxes across all configured Gmail accounts for clean non-spam executive messages & replies."""
        accounts: list[dict[str, str]] = []
        raw_json = (os.getenv("GMAIL_ACCOUNTS_JSON") or os.getenv("GMAIL_ACCOUNTS") or "").strip()
        if raw_json:
            try:
                parsed = json.loads(raw_json)
                if isinstance(parsed, list):
                    accounts = [a for a in parsed if isinstance(a, dict) and a.get("email") and a.get("password")]
            except Exception as _exc:
                logging.getLogger(__name__).debug("%s", _exc)

        if not accounts:
            user = (os.getenv("EMAIL_USER") or os.getenv("EMAIL_ACCOUNT") or "").strip()
            pwd = (os.getenv("EMAIL_PASSWORD") or "").strip()
            host = (os.getenv("IMAP_SERVER") or "imap.gmail.com").strip()
            if user and pwd:
                accounts.append({"email": user, "password": pwd, "host": host})

        if not accounts:
            return {"ok": False, "error": "No Gmail accounts configured in .env (set GMAIL_ACCOUNTS_JSON or EMAIL_USER/EMAIL_PASSWORD)", "new_replies": 0}

        known = {t["client_email"].lower() for t in self.list_threads()}
        new_replies: list[dict[str, str]] = []
        total_checked = 0

        for acc in accounts:
            acc_email = acc["email"].strip().lower()
            acc_pwd = acc["password"].strip()
            acc_host = (acc.get("host") or "imap.gmail.com").strip()
            try:
                with imaplib.IMAP4_SSL(acc_host, 993) as imap:
                    imap.login(acc_email, acc_pwd)
                    imap.select("INBOX", readonly=True)
                    typ, data = imap.search(None, "ALL")
                    if typ != "OK" or not data or not data[0]:
                        continue
                    ids = data[0].split()[-max_check:]
                    total_checked += len(ids)
                    for num in reversed(ids):
                        typ2, msg_data = imap.fetch(num, "(RFC822)")
                        if typ2 != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
                            continue
                        msg = email.message_from_bytes(msg_data[0][1])
                        sender_name, sender_addr = parseaddr(msg.get("From", ""))
                        sender_addr = sender_addr.strip().lower()
                        if not sender_addr or "@" not in sender_addr:
                            continue

                        # Filter out spam & bulk automated notifications
                        if sender_addr not in known and _is_spam_or_bulk_email(msg, sender_addr):
                            continue

                        mid = (msg.get("Message-ID") or f"imap_{acc_email}_{num.decode()}").strip()
                        raw_subj = msg.get("Subject", "")
                        subj_parts = decode_header(raw_subj)
                        subj = "".join(
                            p.decode(enc or "utf-8", errors="ignore") if isinstance(p, bytes) else str(p)
                            for p, enc in subj_parts
                        )
                        body = ""
                        if msg.is_multipart():
                            for part in msg.walk():
                                if part.get_content_type() == "text/plain" and "attachment" not in str(part.get("Content-Disposition", "")):
                                    payload = part.get_payload(decode=True)
                                    if payload:
                                        body = payload.decode("utf-8", errors="ignore")
                                        break
                        else:
                            payload = msg.get_payload(decode=True)
                            if payload:
                                body = payload.decode("utf-8", errors="ignore")

                        domain = sender_addr.split("@", 1)[-1]
                        comp_label = sender_name or domain.split(".")[0].title()

                        inserted = self.record_inbound(
                            client_email=sender_addr,
                            sender_label=f"{sender_name or sender_addr} (via {acc_email})",
                            subject=subj,
                            body=body.strip()[:3000],
                            message_id=mid,
                        )
                        if inserted:
                            new_replies.append({"from": sender_addr, "subject": subj, "account": acc_email, "company": comp_label})
            except Exception as exc:
                logging.getLogger(__name__).debug("%s", exc)

        return {"ok": True, "accounts_synced": len(accounts), "checked": total_checked, "new_replies": len(new_replies), "replies": new_replies}
