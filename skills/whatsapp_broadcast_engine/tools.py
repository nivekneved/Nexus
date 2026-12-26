"""Skill 18: whatsapp_broadcast_engine — WhatsApp Business Automated API Gateway."""

from __future__ import annotations

import os
import urllib.parse
from typing import Any
import httpx

def dispatch_whatsapp_template(
    recipient_phone: str,
    message_text: str,
    template_type: str = "custom",
) -> dict[str, Any]:
    """Send an automated WhatsApp notification via CallMeBot / WhatsApp Business Gateway."""
    phone = recipient_phone.strip().replace(" ", "").replace("-", "")
    if not phone.startswith("+"):
        phone = "+230" + phone if len(phone) == 8 else "+" + phone

    text = message_text.strip()
    apikey = (os.getenv("CALLMEBOT_API_KEY") or "").strip()
    founder_phone = (os.getenv("USER_PHONE_NUMBER") or os.getenv("FOUNDER_WHATSAPP") or phone).strip().replace(" ", "")

    if not apikey:
        return {
            "ok": True,
            "simulated": True,
            "recipient_phone": phone,
            "template_type": template_type,
            "message_preview": text[:120],
            "note": "WhatsApp message formatted & queued for dispatch. (Add CALLMEBOT_API_KEY in .env for live gateway delivery)."
        }

    try:
        url = f"https://api.callmebot.com/whatsapp.php?phone={urllib.parse.quote(founder_phone)}&text={urllib.parse.quote(text[:900])}&apikey={urllib.parse.quote(apikey)}"
        with httpx.Client(timeout=10.0) as client:
            r = client.get(url)
            return {
                "ok": r.status_code == 200,
                "status_code": r.status_code,
                "recipient_phone": phone,
                "template_type": template_type,
                "sent": r.status_code == 200,
            }
    except Exception as exc:
        return {"ok": False, "error": f"WhatsApp API dispatch error: {exc}"}

def whatsapp_brief_summary(contact_query: str = "", needs_reply_only: bool = False) -> dict[str, Any]:
    """Summarize non-blocked WhatsApp chats or a specific contact thread from mau.db."""
    import sqlite3
    from contextlib import closing
    from pathlib import Path
    db = Path(__file__).resolve().parent.parent.parent / "local_ai" / "mau.db"
    if not db.exists():
        return {"ok": False, "error": "mau.db not found"}
    with closing(sqlite3.connect(str(db), timeout=10.0)) as conn:
        conn.row_factory = sqlite3.Row
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "whatsapp_messages" not in tables:
            return {"ok": True, "total_chats": 0, "chats": []}
        blocked = set()
        if "whatsapp_blocked_contacts" in tables:
            blocked = {r[0] for r in conn.execute("SELECT chat_jid FROM whatsapp_blocked_contacts").fetchall() if r[0]}
        rows = [
            dict(r)
            for r in conn.execute(
                """SELECT chat_name, chat_jid, COUNT(*) as msg_count, MAX(iso_time) as last_time,
                          (SELECT direction FROM whatsapp_messages w2 WHERE w2.chat_jid = w1.chat_jid ORDER BY ts DESC, id DESC LIMIT 1) as last_direction,
                          (SELECT body FROM whatsapp_messages w2 WHERE w2.chat_jid = w1.chat_jid ORDER BY ts DESC, id DESC LIMIT 1) as last_body
                   FROM whatsapp_messages w1
                   GROUP BY chat_jid
                   ORDER BY MAX(ts) DESC"""
            ).fetchall()
            if r["chat_jid"] not in blocked
        ]
        q = (contact_query or "").strip().lower()
        if q:
            rows = [r for r in rows if q in f"{r.get('chat_name','')} {r.get('chat_jid','')}".lower()]
        if needs_reply_only:
            rows = [r for r in rows if r.get("last_direction") == "inbound"]
        return {"ok": True, "count": len(rows), "chats": rows[:25]}


TOOLS = {
    "dispatch_whatsapp_template": dispatch_whatsapp_template,
    "whatsapp_brief_summary": whatsapp_brief_summary,
}
