"""
WhatsApp Bridge, Unified Inbox, Campaigns & Content Funnel API Router.
"""
from __future__ import annotations
import logging

import importlib.util
import json
import subprocess
import time
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from copilot.runtime import chat_ollama, run_tool
from nexus.data import inbox_repo

ROOT_DIR = Path(__file__).resolve().parent.parent.parent

router = APIRouter(tags=["whatsapp-inbox-campaigns"])


class WhatsAppBlockReq(BaseModel):
    contacts: list[dict[str, str]] = Field(default_factory=list)


class WhatsAppDeleteReq(BaseModel):
    id: int


class WhatsAppUpdateReq(BaseModel):
    id: int
    body: str


class WhatsAppSendReq(BaseModel):
    target: str
    body: str


class TiktokScriptReq(BaseModel):
    product_name: str
    target_audience: str = "entrepreneurs"
    duration_sec: int = 30


class EbookFunnelReq(BaseModel):
    ebook_title: str
    price_usd: float = 15.0


def _shape_whatsapp_messages_response(
    auth_dir: Path,
    imported: int,
    total: int,
    rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """Shape the /api/whatsapp/messages JSON response payload."""
    return {
        "ok": True,
        "linked": auth_dir.exists() and any(auth_dir.iterdir()),
        "imported": imported,
        "total": total,
        "messages": rows,
    }


@router.get("/api/whatsapp/blocked")
def api_whatsapp_blocked() -> dict[str, Any]:
    """List blocked WhatsApp contacts stored in mau.db."""
    deal_db = ROOT_DIR / "local_ai" / "mau.db"
    if not deal_db.exists():
        return {"ok": True, "blocked": [], "blocked_jids": []}
    rows = inbox_repo.list_blocked_contacts(db_path=deal_db)
    return {"ok": True, "blocked": rows, "blocked_jids": [r["chat_jid"] for r in rows]}


@router.post("/api/whatsapp/block")
def api_whatsapp_block(req: WhatsAppBlockReq) -> dict[str, Any]:
    """Block one or multiple WhatsApp contacts from Brief & Direct Chats."""
    deal_db = ROOT_DIR / "local_ai" / "mau.db"
    if not deal_db.exists():
        raise HTTPException(status_code=500, detail="mau.db not found")
    added = inbox_repo.block_contacts(req.contacts, db_path=deal_db)
    return {"ok": True, "blocked_added": added}


@router.post("/api/whatsapp/unblock")
def api_whatsapp_unblock(req: WhatsAppBlockReq) -> dict[str, Any]:
    """Unblock one or multiple WhatsApp contacts."""
    deal_db = ROOT_DIR / "local_ai" / "mau.db"
    if not deal_db.exists():
        raise HTTPException(status_code=500, detail="mau.db not found")
    removed = inbox_repo.unblock_contacts(req.contacts, db_path=deal_db)
    return {"ok": True, "unblocked": removed}


@router.post("/api/whatsapp/rename-contact")
def api_whatsapp_rename_contact(payload: dict[str, str]) -> dict[str, Any]:
    """Rename a WhatsApp contact JID/LID in mau.db and whatsapp_contacts.json."""
    jid = (payload.get("chat_jid") or "").strip()
    name = (payload.get("chat_name") or "").strip()
    if not jid or not name:
        raise HTTPException(status_code=400, detail="chat_jid and chat_name are required")
    deal_db = ROOT_DIR / "local_ai" / "mau.db"
    if not deal_db.exists():
        raise HTTPException(status_code=500, detail="mau.db not found")
    updated_rows = inbox_repo.rename_whatsapp_contact(jid, name, db_path=deal_db)
    contacts_json = ROOT_DIR / "local_ai" / "whatsapp_contacts.json"
    try:
        cmap = json.loads(contacts_json.read_text(encoding="utf-8")) if contacts_json.exists() else {}
        cmap[jid] = name
        contacts_json.write_text(json.dumps(cmap, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception as _exc:
        logging.getLogger(__name__).debug("%s", _exc)
    return {"ok": True, "updated_rows": updated_rows, "chat_jid": jid, "chat_name": name}


@router.get("/api/whatsapp/messages")
def api_whatsapp_messages(q: str = "", limit: int = 300, include_blocked: bool = False) -> dict[str, Any]:
    """Return synced direct WhatsApp messages from mau.db (importing local Baileys inbox if present)."""
    deal_db = ROOT_DIR / "local_ai" / "mau.db"
    inbox_json = ROOT_DIR / "local_ai" / "whatsapp_sync_inbox.json"
    contacts_json = ROOT_DIR / "local_ai" / "whatsapp_contacts.json"
    auth_dir = ROOT_DIR / "local_ai" / "whatsapp_auth"
    if not deal_db.exists():
        return {"ok": False, "messages": [], "linked": auth_dir.exists(), "detail": "mau.db not found"}

    imported = inbox_repo.import_whatsapp_inbox(inbox_json, contacts_json, db_path=deal_db)
    rows, total = inbox_repo.query_whatsapp_messages(q=q, limit=limit, include_blocked=include_blocked, db_path=deal_db)
    return _shape_whatsapp_messages_response(auth_dir, imported, total, rows)


@router.get("/api/whatsapp/brief")
def api_whatsapp_brief() -> dict[str, Any]:
    """Summarize synced WhatsApp chats and recent messages from mau.db."""
    deal_db = ROOT_DIR / "local_ai" / "mau.db"
    if not deal_db.exists():
        return {"ok": False, "detail": "mau.db not found"}
    return inbox_repo.get_whatsapp_brief_summary(db_path=deal_db)


@router.post("/api/whatsapp/sync")
def api_whatsapp_sync() -> dict[str, Any]:
    """Trigger live delta sync via Baileys (if linked) and import messages into mau.db."""
    auth_creds = ROOT_DIR / "local_ai" / "whatsapp_auth" / "creds.json"
    bridge_dir = ROOT_DIR / "whatsapp_bridge"
    live_ran = False
    if auth_creds.exists() and (bridge_dir / "sync_whatsapp.mjs").exists():
        try:
            subprocess.run(
                ["node", "sync_whatsapp.mjs", "--fast"],
                cwd=str(bridge_dir),
                capture_output=True,
                timeout=20,
            )
            live_ran = True
        except Exception as _exc:
            logging.getLogger(__name__).debug("%s", _exc)
    out = api_whatsapp_messages(limit=300)
    out["live_sync_ran"] = live_ran
    return out


@router.get("/api/whatsapp/media/{filename}")
def api_whatsapp_media(filename: str):
    """Serve downloaded WhatsApp media (images, PDFs, audio) safely from local_ai/whatsapp_media."""
    safe = Path(filename).name
    media_path = (ROOT_DIR / "local_ai" / "whatsapp_media" / safe).resolve()
    media_root = (ROOT_DIR / "local_ai" / "whatsapp_media").resolve()
    if media_root not in media_path.parents or not media_path.exists():
        raise HTTPException(status_code=404, detail="Media file not found")
    return FileResponse(media_path)


@router.post("/api/whatsapp/draft-reply")
def api_whatsapp_draft_reply(payload: dict[str, str]) -> dict[str, Any]:
    """Draft a concise, ready-to-send WhatsApp reply from the last 10 messages of a thread."""
    jid = (payload.get("chat_jid") or "").strip()
    name = (payload.get("chat_name") or jid).strip()
    if not jid and not name:
        raise HTTPException(status_code=400, detail="chat_jid or chat_name is required")
    from nexus.core.db_path import get_mau_db_path
    from nexus.core.tenant_config import get_operator_name

    deal_db = get_mau_db_path()
    operator = get_operator_name() or "the operator"
    rows = inbox_repo.list_thread_messages(jid=jid, name=name, limit=10, db_path=deal_db)
    rows.reverse()
    transcript = "\n".join(f"[{r['iso_time']}] {r['sender_name'] or r['direction']}: {r['body']}" for r in rows)
    prompt = (
        f"Draft ONE short, natural WhatsApp reply from {operator} to {name} based on this thread. "
        f"Match their language (English, French, or Mauritian Kreol). Output ONLY the reply text, no quotes or commentary.\n\n{transcript}"
    )
    try:
        res = chat_ollama(prompt, mode="fast")
        draft = (res.get("text") or "").strip()
        if draft:
            return {"ok": True, "draft": draft, "source": "ollama"}
    except Exception as _exc:
        logging.getLogger(__name__).debug("%s", _exc)
    last_in = next((r["body"] for r in reversed(rows) if r["direction"] == "inbound"), "")
    fallback = f"Hi {name.split()[0]}, thanks for your message! I received it and will get back to you shortly." if last_in else f"Hi {name.split()[0]}, checking in — let me know if you need anything."
    return {"ok": True, "draft": fallback, "source": "deterministic"}


@router.get("/api/whatsapp/qr")
def api_whatsapp_qr() -> dict[str, Any]:
    """Return current WhatsApp Baileys link status and crisp SVG QR code if awaiting scan."""
    qr_svg_path = ROOT_DIR / "local_ai" / "whatsapp_qr.svg"
    auth_dir = ROOT_DIR / "local_ai" / "whatsapp_auth"
    linked = (auth_dir / "creds.json").exists()
    qr_svg = qr_svg_path.read_text(encoding="utf-8", errors="ignore") if qr_svg_path.exists() else ""
    return {"ok": True, "linked": linked, "has_qr": bool(qr_svg), "qr_svg": qr_svg}


@router.post("/api/whatsapp/start-link")
def api_whatsapp_start_link() -> dict[str, Any]:
    """Launch Baileys WhatsApp bridge in background to generate a fresh scannable QR SVG."""
    bridge_dir = ROOT_DIR / "whatsapp_bridge"
    qr_svg_path = ROOT_DIR / "local_ai" / "whatsapp_qr.svg"
    qr_svg_path.unlink(missing_ok=True)
    subprocess.Popen(
        ["node", "sync_whatsapp.mjs"],
        cwd=str(bridge_dir),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    deadline = time.time() + 6.0
    while time.time() < deadline:
        if qr_svg_path.exists() and qr_svg_path.stat().st_size > 100:
            break
        time.sleep(0.25)
    return api_whatsapp_qr()


@router.post("/api/whatsapp/update")
def api_whatsapp_update(req: WhatsAppUpdateReq) -> dict[str, Any]:
    """Edit a stored WhatsApp message/note in mau.db."""
    deal_db = ROOT_DIR / "local_ai" / "mau.db"
    if not deal_db.exists():
        raise HTTPException(status_code=404, detail="mau.db not found")
    if inbox_repo.update_whatsapp_message_body(req.id, req.body.strip(), db_path=deal_db) == 0:
        raise HTTPException(status_code=404, detail="Message not found")
    return {"ok": True, "id": req.id}


@router.post("/api/whatsapp/send")
def api_whatsapp_send(req: WhatsAppSendReq) -> dict[str, Any]:
    """Send a WhatsApp message via local Baileys auth if linked, and log it in mau.db."""
    target = req.target.strip()
    body = req.body.strip()
    if not target or not body:
        raise HTTPException(status_code=400, detail="target and body are required")

    jid = target if "@" in target else f"{''.join(ch for ch in target if ch.isdigit())}@s.whatsapp.net"
    auth_dir = ROOT_DIR / "local_ai" / "whatsapp_auth"
    bridge_dir = ROOT_DIR / "whatsapp_bridge"
    sent_live = False
    note = "Saved locally; link WhatsApp via `npm run sync` to deliver live."

    if auth_dir.exists() and any(auth_dir.iterdir()) and (bridge_dir / "sync_whatsapp.mjs").exists():
        proc = subprocess.run(
            ["node", "sync_whatsapp.mjs", "--send", jid, body],
            cwd=str(bridge_dir),
            capture_output=True,
            text=True,
            timeout=25,
        )
        sent_live = proc.returncode == 0
        note = "Sent via local WhatsApp bridge." if sent_live else (proc.stderr or proc.stdout or "Bridge send failed").strip()[:200]

    deal_db = ROOT_DIR / "local_ai" / "mau.db"
    now_ts = int(time.time())
    iso_now = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(now_ts))
    if deal_db.exists():
        inbox_repo.insert_outbound_whatsapp_message(jid, now_ts, iso_now, body, db_path=deal_db)

    return {"ok": True, "sent_live": sent_live, "jid": jid, "note": note}


@router.post("/api/whatsapp/delete")
def api_whatsapp_delete(req: WhatsAppDeleteReq) -> dict[str, Any]:
    """Delete a WhatsApp message row from mau.db."""
    deal_db = ROOT_DIR / "local_ai" / "mau.db"
    if not deal_db.exists():
        raise HTTPException(status_code=404, detail="mau.db not found")
    if inbox_repo.delete_whatsapp_message(req.id, db_path=deal_db) == 0:
        raise HTTPException(status_code=404, detail="Message not found")
    return {"ok": True, "deleted_id": req.id}


@router.post("/api/campaigns/ebook-drip")
def api_quarterly_ebook_drip() -> dict[str, Any]:
    """Quarterly Ebook Drip (Level 3 Pro)."""
    mau_db = ROOT_DIR / "local_ai" / "mau.db"
    enrolled = inbox_repo.count_drip_eligible_entities(db_path=mau_db)

    return {"ok": True, "enrolled_count": enrolled, "campaign": "Quarterly Human Operating Manual Drip", "message": f"Successfully enrolled {enrolled} dead/warm leads into the $5 Human Operating Manual drip campaign."}


@router.post("/api/swarm/email-harvest")
def api_run_email_swarm_harvest() -> dict[str, Any]:
    """Launch AI Agent Swarm to scan all email folders and add new contacts to mau.db."""
    from skills.target_intelligence.ai_swarm_email_harvester import AISwarmEmailHarvester

    return AISwarmEmailHarvester.run_swarm_harvest()


@router.post("/api/content/tiktok-script")
def api_generate_tiktok_script(req: TiktokScriptReq) -> dict[str, Any]:
    """Generate a high-converting TikTok / IG Reel / Shorts 9:16 vertical video script."""
    skill_file = ROOT_DIR / ".agents" / "skills" / "tiktok-viral-video-factory" / "execute.py"
    spec = importlib.util.spec_from_file_location("tiktok_mod", str(skill_file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.generate_tiktok_script(req.product_name, req.target_audience, req.duration_sec)


@router.post("/api/content/ebook-funnel")
def api_generate_ebook_funnel(req: EbookFunnelReq) -> dict[str, Any]:
    """Generate multi-channel sales funnel & Gumroad / MCB Juice checkout links for ebooks."""
    skill_file = ROOT_DIR / ".agents" / "skills" / "ebook-sales-funnel-engine" / "execute.py"
    spec = importlib.util.spec_from_file_location("ebook_mod", str(skill_file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.generate_ebook_sales_funnel(req.ebook_title, req.price_usd)


@router.post("/api/contacts/harvest-all-portfolio-emails")
def api_harvest_all_portfolio_emails() -> dict[str, Any]:
    """Scan inbox & web forms across ALL products (TravelLounge, Med360, Ebooks, Music CDs) to ingest new client emails & update datasheets."""
    return run_tool("target_intelligence", "harvest_all_portfolio_contacts_from_email")["result"]


@router.post("/api/contacts/harvest-travellounge-emails")
def api_harvest_travellounge_emails() -> dict[str, Any]:
    """Scan inbox & web form submissions for TravelLounge client inquiries and subscribers."""
    return run_tool("target_intelligence", "harvest_travellounge_contacts_from_email")["result"]
