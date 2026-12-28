"""Repository for WhatsApp messages, blocked contacts, and drip-campaign enrollment counts."""

from __future__ import annotations
import logging

import json
from pathlib import Path
import re
from typing import Any

from nexus.core.db_path import get_mau_db_path
from nexus.data.db import execute_write, fetch_all, fetch_one, get_connection

MAU_DB = get_mau_db_path()


def ensure_blocked_table(db_path: Path = MAU_DB) -> None:
    execute_write(
        """CREATE TABLE IF NOT EXISTS whatsapp_blocked_contacts (
            chat_jid TEXT PRIMARY KEY,
            chat_name TEXT DEFAULT '',
            blocked_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""",
        db_path=db_path,
    )


def ensure_whatsapp_messages_table(db_path: Path = MAU_DB) -> None:
    with get_connection(db_path=db_path, row_factory=False) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS whatsapp_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                msg_id TEXT UNIQUE,
                chat_jid TEXT,
                chat_name TEXT,
                sender_name TEXT,
                direction TEXT,
                ts INTEGER,
                iso_time TEXT,
                body TEXT,
                media_file TEXT DEFAULT '',
                media_type TEXT DEFAULT ''
            )"""
        )
        existing_cols = {r[1] for r in conn.execute("PRAGMA table_info(whatsapp_messages)").fetchall()}
        if "media_file" not in existing_cols:
            conn.execute("ALTER TABLE whatsapp_messages ADD COLUMN media_file TEXT DEFAULT ''")
        if "media_type" not in existing_cols:
            conn.execute("ALTER TABLE whatsapp_messages ADD COLUMN media_type TEXT DEFAULT ''")
        conn.commit()


def list_blocked_contacts(db_path: Path = MAU_DB) -> list[dict[str, Any]]:
    ensure_blocked_table(db_path=db_path)
    return fetch_all(
        "SELECT chat_jid, chat_name, blocked_at FROM whatsapp_blocked_contacts ORDER BY blocked_at DESC",
        db_path=db_path,
    )


def block_contacts(contacts: list[dict[str, str]], db_path: Path = MAU_DB) -> int:
    ensure_blocked_table(db_path=db_path)
    added = 0
    with get_connection(db_path=db_path, row_factory=False) as conn:
        for c in contacts:
            jid = (c.get("chat_jid") or "").strip()
            name = (c.get("chat_name") or jid).strip()
            if jid:
                conn.execute("INSERT OR REPLACE INTO whatsapp_blocked_contacts (chat_jid, chat_name) VALUES (?, ?)", (jid, name))
                added += 1
        conn.commit()
    return added


def unblock_contacts(contacts: list[dict[str, str]], db_path: Path = MAU_DB) -> int:
    ensure_blocked_table(db_path=db_path)
    removed = 0
    with get_connection(db_path=db_path, row_factory=False) as conn:
        for c in contacts:
            jid = (c.get("chat_jid") or "").strip()
            if jid:
                cur = conn.execute("DELETE FROM whatsapp_blocked_contacts WHERE chat_jid = ?", (jid,))
                removed += cur.rowcount
        conn.commit()
    return removed


def rename_whatsapp_contact(jid: str, name: str, db_path: Path = MAU_DB) -> int:
    with get_connection(db_path=db_path, row_factory=False) as conn:
        cur = conn.execute("UPDATE whatsapp_messages SET chat_name = ? WHERE chat_jid = ?", (name, jid))
        conn.execute(
            "UPDATE whatsapp_messages SET sender_name = ? WHERE chat_jid = ? AND direction = 'inbound' AND sender_name GLOB '[0-9]*'",
            (name, jid),
        )
        conn.commit()
        return cur.rowcount


def _resolve_contact_names(conn: Any, contacts_json: Path) -> None:
    if contacts_json.exists():
        cmap = json.loads(contacts_json.read_text(encoding="utf-8") or "{}")
        for cjid, cname in cmap.items():
            if cjid and cname and not str(cname).isdigit():
                conn.execute(
                    "UPDATE whatsapp_messages SET chat_name = ? WHERE chat_jid = ? AND (chat_name GLOB '[0-9]*' OR chat_name = '')",
                    (str(cname), str(cjid)),
                )
    numeric_jids = [
        r[0]
        for r in conn.execute(
            "SELECT DISTINCT chat_jid FROM whatsapp_messages WHERE chat_name GLOB '[0-9]*' OR chat_name = ''"
        ).fetchall()
    ]
    if not numeric_jids:
        return
    ent_rows = conn.execute(
        "SELECT legal_name, phones, whatsapp FROM entities WHERE coalesce(phones,'') != '' OR coalesce(whatsapp,'') != ''"
    ).fetchall()
    digit_map: dict[str, str] = {}
    for ename, phs, wa in ent_rows:
        for raw_num in f"{phs or ''} {wa or ''}".replace(",", " ").split():
            digits = re.sub(r"\D", "", raw_num)
            if len(digits) >= 8 and ename:
                digit_map[digits[-8:]] = ename
    for njid in numeric_jids:
        nd = re.sub(r"\D", "", njid.split("@")[0])
        if len(nd) >= 8 and nd[-8:] in digit_map:
            conn.execute(
                "UPDATE whatsapp_messages SET chat_name = ? WHERE chat_jid = ? AND (chat_name GLOB '[0-9]*' OR chat_name = '')",
                (digit_map[nd[-8:]], njid),
            )


def import_whatsapp_inbox(inbox_json: Path, contacts_json: Path, db_path: Path = MAU_DB) -> int:
    ensure_whatsapp_messages_table(db_path=db_path)
    if not inbox_json.exists():
        return 0
    imported = 0
    try:
        items = json.loads(inbox_json.read_text(encoding="utf-8") or "[]")
        with get_connection(db_path=db_path, row_factory=False) as conn:
            for m in items if isinstance(items, list) else []:
                mid = str(m.get("msg_id") or "")
                if not mid:
                    continue
                cur = conn.execute(
                    """INSERT OR IGNORE INTO whatsapp_messages
                       (msg_id, chat_jid, chat_name, sender_name, direction, ts, iso_time, body, media_file, media_type)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        mid, str(m.get("chat_jid") or ""), str(m.get("chat_name") or ""),
                        str(m.get("sender_name") or ""), str(m.get("direction") or "inbound"),
                        int(m.get("ts") or 0), str(m.get("iso_time") or ""), str(m.get("body") or ""),
                        str(m.get("media_file") or ""), str(m.get("media_type") or ""),
                    ),
                )
                imported += cur.rowcount
                if m.get("media_file"):
                    conn.execute(
                        "UPDATE whatsapp_messages SET media_file = ?, media_type = ? WHERE msg_id = ? AND (media_file IS NULL OR media_file = '')",
                        (str(m.get("media_file") or ""), str(m.get("media_type") or ""), mid),
                    )
            _resolve_contact_names(conn, contacts_json)
            conn.commit()
    except Exception as _exc:
        logging.getLogger(__name__).debug("%s", _exc)
    return imported


def query_whatsapp_messages(q: str = "", limit: int = 300, include_blocked: bool = False, db_path: Path = MAU_DB) -> tuple[list[dict[str, Any]], int]:
    blocked_jids = set() if include_blocked else {r["chat_jid"] for r in list_blocked_contacts(db_path=db_path) if r.get("chat_jid")}
    capped = max(1, min(limit, 1000))
    q_low = q.strip().lower()
    if q_low:
        rows = fetch_all(
            """SELECT * FROM whatsapp_messages
               WHERE lower(coalesce(chat_name,'') || ' ' || coalesce(sender_name,'') || ' ' || coalesce(body,'')) LIKE ?
               ORDER BY ts DESC, id DESC LIMIT ?""",
            (f"%{q_low}%", capped),
            db_path=db_path,
        )
    else:
        rows = fetch_all("SELECT * FROM whatsapp_messages ORDER BY ts DESC, id DESC LIMIT ?", (capped,), db_path=db_path)
    filtered = [r for r in rows if r.get("chat_jid") not in blocked_jids]
    tot_row = fetch_one("SELECT COUNT(*) AS cnt FROM whatsapp_messages", db_path=db_path)
    return filtered, int(tot_row["cnt"]) if tot_row else 0


def get_whatsapp_brief_summary(db_path: Path = MAU_DB) -> dict[str, Any]:
    tables = {r["name"] for r in fetch_all("SELECT name FROM sqlite_master WHERE type='table'", db_path=db_path)}
    if "whatsapp_messages" not in tables:
        return {"ok": True, "total_messages": 0, "total_chats": 0, "inbound_count": 0, "outbound_count": 0, "recent_chats": []}
    blocked_jids = {r["chat_jid"] for r in list_blocked_contacts(db_path=db_path) if r.get("chat_jid")}
    rows = fetch_all(
        """SELECT chat_name, chat_jid, COUNT(*) as msg_count, MAX(iso_time) as last_time,
                  (SELECT direction FROM whatsapp_messages w2 WHERE w2.chat_jid = w1.chat_jid ORDER BY ts DESC, id DESC LIMIT 1) as last_direction,
                  (SELECT body FROM whatsapp_messages w2 WHERE w2.chat_jid = w1.chat_jid ORDER BY ts DESC, id DESC LIMIT 1) as last_body
           FROM whatsapp_messages w1 GROUP BY chat_jid ORDER BY MAX(ts) DESC""",
        db_path=db_path,
    )
    chats = [{**r, "is_group": str(r["chat_jid"] or "").endswith("@g.us"), "needs_reply": r["last_direction"] == "inbound"} for r in rows if r["chat_jid"] not in blocked_jids]
    if blocked_jids:
        ph = ",".join("?" for _ in blocked_jids)
        inbound = int((fetch_one(f"SELECT COUNT(*) AS cnt FROM whatsapp_messages WHERE direction = 'inbound' AND chat_jid NOT IN ({ph})", tuple(blocked_jids), db_path=db_path) or {}).get("cnt") or 0)
        outbound = int((fetch_one(f"SELECT COUNT(*) AS cnt FROM whatsapp_messages WHERE direction = 'outbound' AND chat_jid NOT IN ({ph})", tuple(blocked_jids), db_path=db_path) or {}).get("cnt") or 0)
    else:
        inbound = int((fetch_one("SELECT COUNT(*) AS cnt FROM whatsapp_messages WHERE direction = 'inbound'", db_path=db_path) or {}).get("cnt") or 0)
        outbound = int((fetch_one("SELECT COUNT(*) AS cnt FROM whatsapp_messages WHERE direction = 'outbound'", db_path=db_path) or {}).get("cnt") or 0)
    return {
        "ok": True,
        "total_messages": sum(int(c["msg_count"] or 0) for c in chats),
        "total_chats": len(chats),
        "needs_reply_count": sum(1 for c in chats if c["needs_reply"]),
        "inbound_count": inbound,
        "outbound_count": outbound,
        "recent_chats": chats,
    }


def list_thread_messages(jid: str = "", name: str = "", limit: int = 10, db_path: Path = MAU_DB) -> list[dict[str, Any]]:
    if not db_path.exists():
        return []
    if jid:
        return fetch_all("SELECT sender_name, direction, iso_time, body FROM whatsapp_messages WHERE chat_jid = ? ORDER BY ts DESC, id DESC LIMIT ?", (jid, int(limit)), db_path=db_path)
    return fetch_all("SELECT sender_name, direction, iso_time, body FROM whatsapp_messages WHERE LOWER(chat_name) LIKE ? ORDER BY ts DESC, id DESC LIMIT ?", (f"%{name.lower()}%", int(limit)), db_path=db_path)


def update_whatsapp_message_body(msg_id: int, body: str, db_path: Path = MAU_DB) -> int:
    with get_connection(db_path=db_path, row_factory=False) as conn:
        cur = conn.execute("UPDATE whatsapp_messages SET body = ? WHERE id = ?", (body, msg_id))
        conn.commit()
        return cur.rowcount


def insert_outbound_whatsapp_message(jid: str, ts: int, iso_time: str, body: str, db_path: Path = MAU_DB) -> None:
    ensure_whatsapp_messages_table(db_path=db_path)
    execute_write(
        """INSERT INTO whatsapp_messages (msg_id, chat_jid, chat_name, sender_name, direction, ts, iso_time, body)
           VALUES (?, ?, ?, 'Deven (Me)', 'outbound', ?, ?, ?)""",
        (f"local_out_{ts}", jid, jid.split("@")[0], ts, iso_time, body),
        db_path=db_path,
    )


def delete_whatsapp_message(msg_id: int, db_path: Path = MAU_DB) -> int:
    with get_connection(db_path=db_path, row_factory=False) as conn:
        cur = conn.execute("DELETE FROM whatsapp_messages WHERE id = ?", (msg_id,))
        conn.commit()
        return cur.rowcount


def count_drip_eligible_entities(db_path: Path = MAU_DB) -> int:
    if not db_path.exists():
        return 0
    row = fetch_one("SELECT count(*) AS cnt FROM entities WHERE lifecycle_status IN ('prospect', 'dead_case');", db_path=db_path)
    return int(row["cnt"]) if row else 0
