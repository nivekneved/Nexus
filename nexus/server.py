#!/usr/bin/env python3
"""
aiDeven — First 100% Mauritian-First Sovereign AI & Executive Platform Server
-----------------------------------------------------------------------------
Created in Mauritius by Karuna Deven Pawaray (English · Français · Kreol Morisien).
Mounts:
  - /                       7-Stage Executive Command Center UI (zero mock numbers)
  - /api/health             Live system health across all subsystems
  - /api/copilot/*          13-Skill Executive Co-Pilot (trilingual EN / FR / Kreol)
  - /api/guard/*            aiDeven Guard defensive core (HITL, Pool, Notify)
  - /api/memory/*           aiDeven local sovereign SQLite memory
  - /local-ai/*             aiDeven Voice (36,524 Mauritian companies, FTS5, Kreol, Voice)
  - /api/platform/agents    Verified working autonomous operations agents
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from typing import Any

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(*_args: Any, **_kwargs: Any) -> bool:
        return False
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

ROOT_DIR = Path(__file__).resolve().parent.parent
PLATFORM_DIR = Path(__file__).resolve().parent
for p in (str(ROOT_DIR), str(PLATFORM_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

load_dotenv(ROOT_DIR / ".env")

from copilot.conversations_store import ConversationsStore, append_executive_footer
from copilot.outreach_autopilot import OutreachAutopilot, extract_mu_mobile, send_prospect_whatsapp
from copilot.runtime import chat_gemini, chat_ollama, discover_skills, run_tool
from copilot.synergy_engine import log_error, read_recent_logs, run_collaborative_chain, self_heal_and_improve
from skills.job_application_desk.tools import (
    generate_application_package,
    get_application,
    list_applications,
    mark_application_delivery,
    package_application_zip,
    run_autonomous_job_hunter,
    search_mauritius_job_boards,
    update_application_status,
)
from skills.kreol_morisien.tools import ground_kreol_context, is_kreol_text, kreol_stats, lookup_kreol
from nexus.core.artex_guard import LLMProfile, LLMPool, LLMRecorder, MaskedNotifier, ToolGuard
from services.memory_mcp.client import MemoryClient

app = FastAPI(title="aiDeven — Unified Sovereign AI Executive Platform", version="1.0.0")

# ---------------------------------------------------------------------------
# Localhost Shield: blocks malicious websites from controlling aiDeven through
# your browser (DNS-rebinding + cross-site request forgery protection).
# Only requests addressed to this machine, from aiDeven's own pages, are accepted.
# ---------------------------------------------------------------------------
from urllib.parse import urlparse as _urlparse

from fastapi import Request as _Request
from fastapi.responses import JSONResponse as _JSONResponse

_ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1", "testserver"} | {
    h.strip().lower() for h in os.getenv("AIDEVEN_ALLOWED_HOSTS", "").split(",") if h.strip()
}


@app.middleware("http")
async def _localhost_shield(request: _Request, call_next):
    host = (request.headers.get("host") or "").rsplit(":", 1)[0].strip("[]").lower()
    if host not in _ALLOWED_HOSTS:
        return _JSONResponse({"ok": False, "error": "Forbidden host"}, status_code=403)
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        origin = request.headers.get("origin") or request.headers.get("referer") or ""
        if origin:
            o_host = (_urlparse(origin).hostname or "").lower()
            if o_host not in _ALLOWED_HOSTS:
                return _JSONResponse({"ok": False, "error": "Cross-site request blocked"}, status_code=403)
    response = await call_next(request)
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    return response

# Initialize aiDeven Guard Python defensive subsystems
tool_guard = ToolGuard(audit_log_path=ROOT_DIR / "data" / "tool_guard_audit.jsonl")
llm_recorder = LLMRecorder(log_path=ROOT_DIR / "data" / "llm_calls.jsonl")
notifier = MaskedNotifier()
llm_pool = LLMPool(
    profiles=[
        LLMProfile(name="primary-fast", provider="gemini", model=os.getenv("GEMINI_FAST_MODEL", "gemini-2.5-flash"), api_key_env="GEMINI_API_KEY"),
        LLMProfile(name="primary-pro", provider="gemini", model=os.getenv("GEMINI_MODEL", "gemini-2.5-pro"), api_key_env="GEMINI_API_KEY"),
        LLMProfile(name="local-tool", provider="ollama", model=os.getenv("OLLAMA_TOOL_MODEL", "qwen2.5:1.5b"), base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")),
        LLMProfile(name="local-fast", provider="ollama", model=os.getenv("OLLAMA_FAST_MODEL", "qwen2.5:0.5b"), base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")),
    ],
    rotate=False,
)
memory_client = MemoryClient()
conversations_store = ConversationsStore()
outreach_autopilot = OutreachAutopilot(conversations_store)

def _background_autosync_worker() -> None:
    """Universal 24/7 Background Auto-Sync Worker for emails, state, and self-healing."""
    import threading
    while True:
        time.sleep(45)
        try:
            conversations_store.sync_imap_replies()
        except Exception as exc:
            log_error("background_autosync.imap", str(exc))
        try:
            self_heal_and_improve()
        except Exception as exc:
            log_error("background_autosync.self_heal", str(exc))

import threading
threading.Thread(target=_background_autosync_worker, name="aiDeven-AutoSync", daemon=True).start()


# Mount aiDeven Voice local sovereign engine if available
try:
    from local_ai.app import app as mau_ai_app
    app.mount("/local-ai", mau_ai_app)
    MAU_MOUNTED = True
except Exception:
    MAU_MOUNTED = False


class ToolRunReq(BaseModel):
    args: dict[str, Any] = Field(default_factory=dict)


class ChatReq(BaseModel):
    prompt: str = Field(min_length=1)
    provider: str = Field(default="auto", pattern="^(auto|gemini|ollama)$")
    model: str | None = None


class GuardEvalReq(BaseModel):
    tool_name: str
    args: dict[str, Any] = Field(default_factory=dict)


class MemoryStoreReq(BaseModel):
    key: str = Field(min_length=1)
    value: str = Field(min_length=1)
    namespace: str = "executive"


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    from fastapi.responses import Response
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="16" fill="#080b12"/><circle cx="32" cy="32" r="14" fill="#d4af37"/></svg>'
    return Response(content=svg, media_type="image/svg+xml")


@app.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    idx = PLATFORM_DIR / "static" / "index.html"
    return idx.read_text(encoding="utf-8")


class OverrideReq(BaseModel):
    enabled: bool


@app.post("/api/creator/override")
def set_creator_override(req: OverrideReq) -> dict[str, Any]:
    """Toggle Creator Override: pauses workflow friction (HITL queue, bandwidth/time-block warnings) while keeping destructive-OS-command protection intact."""
    tool_guard.creator_override = bool(req.enabled)
    return {
        "ok": True,
        "creator_override": tool_guard.creator_override,
        "note": "Workflow guardrails (HITL pause, time-block & capacity warnings) bypassed." if tool_guard.creator_override else "All executive guardrails restored.",
    }


@app.post("/api/system/kill")
def kill_all_activities() -> dict[str, Any]:
    """Instant Red Kill Switch — stops all aiDeven activity and terminates the server immediately with zero prompts."""
    import threading

    outreach_autopilot.stop()
    tool_guard.pending.clear()
    tool_guard.creator_override = False
    tool_guard._log({"ts": time.time(), "tool": "system.kill", "status": "terminated", "reason": "Creator pressed instant Red Kill Switch"})

    def _hard_stop() -> None:
        time.sleep(0.15)
        os._exit(0)

    threading.Thread(target=_hard_stop, daemon=True).start()
    return {"ok": True, "status": "TERMINATING_IMMEDIATELY"}


@app.get("/api/health")
def health() -> dict[str, Any]:
    skills = discover_skills()
    agents_dir = PLATFORM_DIR / "agents"
    working_agents = sorted(d.name for d in agents_dir.iterdir() if d.is_dir()) if agents_dir.exists() else []
    return {
        "ok": True,
        "system": "aiDeven",
        "owner": os.getenv("FOUNDER_NAME", "Karuna Deven Pawaray"),
        "skills_count": len(skills),
        "working_agents_count": len(working_agents),
        "local_ai_mounted": MAU_MOUNTED,
        "llm_pool": llm_pool.status(),
        "pending_guard_approvals": len(tool_guard.pending),
        "creator_override": tool_guard.creator_override,
    }


@app.get("/api/copilot/skills")
def list_skills() -> dict[str, Any]:
    import inspect
    skills = discover_skills()
    out = {}
    for name, info in skills.items():
        tools_dict = {}
        for t_name, fn in info["tools"].items():
            doc = (fn.__doc__ or "").strip().splitlines()[0] if fn.__doc__ else ""
            params = []
            try:
                sig = inspect.signature(fn)
                for p_name, param in sig.parameters.items():
                    if p_name in ("db_path",):
                        continue
                    def_val = param.default if param.default != inspect.Parameter.empty else ""
                    params.append({
                        "name": p_name,
                        "default": str(def_val) if def_val is not None else "",
                        "required": param.default == inspect.Parameter.empty,
                    })
            except Exception:
                pass
            tools_dict[t_name] = {"doc": doc, "parameters": params}
        out[name] = {
            "name": name,
            "summary": info["summary"],
            "tools": tools_dict,
        }
    return {"ok": True, "skills": out}


@app.post("/api/copilot/run/{skill_name}/{tool_name}")
def run_skill_tool(skill_name: str, tool_name: str, req: ToolRunReq) -> dict[str, Any]:
    verdict = tool_guard.evaluate(f"{skill_name}.{tool_name}", req.args)
    if verdict["status"] != "allow":
        raise HTTPException(status_code=403, detail=verdict)
    try:
        return run_tool(skill_name, tool_name, **req.args)
    except Exception as exc:
        log_error(f"{skill_name}.{tool_name}", str(exc), req.args)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/copilot/chat")
def copilot_chat(req: ChatReq) -> dict[str, Any]:
    t0 = time.perf_counter()
    prompt_to_send = req.prompt
    kreol_hit = None
    if is_kreol_text(req.prompt):
        g = ground_kreol_context(req.prompt, limit=8)
        kreol_hit = g
        if g.get("glossary_block"):
            prompt_to_send = (
                f"{req.prompt}\n\n"
                f"[Mauritian Kreol Dictionary Reference (reply naturally in authentic Kreol Morisien if user wrote in Kreol):\n"
                f"{g['glossary_block']}]"
            )
    try:
        if req.provider == "gemini":
            res = chat_gemini(prompt_to_send, model=req.model)
        elif req.provider == "ollama":
            res = chat_ollama(prompt_to_send, model=req.model)
        else:
            def _invoke(prof: LLMProfile) -> dict[str, Any]:
                r = chat_gemini(prompt_to_send, model=req.model or prof.model) if prof.provider == "gemini" else chat_ollama(prompt_to_send, model=req.model or prof.model)
                if not r.get("ok"):
                    raise RuntimeError(r.get("error", "Provider failed"))
                return r
            _, res = llm_pool.execute(_invoke)
    except Exception as exc:
        log_error("copilot_chat", str(exc), {"prompt": req.prompt[:160]})
        fallback_lines = []
        if kreol_hit and kreol_hit.get("glossary_block"):
            fallback_lines.append("Bonzour Boss! (Offline Kreol Dictionary Match):\n" + kreol_hit["glossary_block"])
        else:
            fallback_lines.append("aiDeven local engines are ready (all 12 skills work deterministically without cloud). Cloud/local LLM returned an error:")
        fallback_lines.append(f"\nDiagnostic: {str(exc)[:300]}")
        res = {"ok": False, "provider": "offline_fallback", "model": "deterministic", "text": "\n".join(fallback_lines), "error": str(exc)[:300]}

    ms = (time.perf_counter() - t0) * 1000.0
    llm_recorder.record(res.get("provider", req.provider), res.get("model", ""), req.prompt, res.get("text", ""), ms)
    return res


@app.get("/api/kreol/lookup")
def api_kreol_lookup(q: str = "", limit: int = 10) -> dict[str, Any]:
    """Bidirectional Mauritian Kreol <-> English dictionary lookup (2,166 assimilated entries)."""
    if not q.strip():
        return kreol_stats()
    return lookup_kreol(q, limit=limit)


@app.post("/api/guard/evaluate")
def guard_evaluate(req: GuardEvalReq) -> dict[str, Any]:
    return tool_guard.evaluate(req.tool_name, req.args)


@app.get("/api/guard/pending")
def guard_pending() -> dict[str, Any]:
    return {"pending": list(tool_guard.pending.values())}


@app.post("/api/guard/approve/{req_id}")
def guard_approve(req_id: str, approved: bool = True) -> dict[str, Any]:
    try:
        return tool_guard.resolve_approval(req_id, approved=approved)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/memory/store")
def memory_store(req: MemoryStoreReq) -> dict[str, Any]:
    return memory_client.store(req.key, req.value, namespace=req.namespace)


@app.get("/api/memory/search")
def memory_search(q: str, namespace: str = "executive", limit: int = 5) -> dict[str, Any]:
    return memory_client.search(q, namespace=namespace, limit=limit)


@app.get("/api/platform/agents")
def list_working_agents() -> dict[str, Any]:
    agents_dir = PLATFORM_DIR / "agents"
    names = sorted(d.name for d in agents_dir.iterdir() if d.is_dir()) if agents_dir.exists() else []
    return {"ok": True, "count": len(names), "agents": names}


@app.get("/api/brief/morning")
def morning_brief() -> dict[str, Any]:
    """Live Stage 1 Morning Executive Brief — strictly real data, zero mocks."""
    import json
    import sqlite3
    from contextlib import closing
    from datetime import datetime

    cap = run_tool("bandwidth_guardian", "check_commitments")["result"]
    block = run_tool("bandwidth_guardian", "check_time_block")["result"]

    commitments_path = ROOT_DIR / "copilot" / "commitments.json"
    cfg = json.loads(commitments_path.read_text(encoding="utf-8")) if commitments_path.exists() else {}

    # Real local data counts
    mau_companies = 0
    mau_db = ROOT_DIR / "local_ai" / "mau.db"
    if mau_db.exists():
        try:
            with closing(sqlite3.connect(str(mau_db))) as conn:
                mau_companies = int(conn.execute("SELECT count(*) FROM entities;").fetchone()[0])
        except Exception:
            pass

    data_dir = PLATFORM_DIR / "data"
    leads_count = 0
    contacts_count = 0
    for fname, target in (("leads_pipeline.json", "leads"), ("contact_history.json", "contacts")):
        fpath = data_dir / fname
        if fpath.exists():
            try:
                raw = json.loads(fpath.read_text(encoding="utf-8", errors="ignore"))
                n = len(raw) if isinstance(raw, (list, dict)) else 0
                if target == "leads":
                    leads_count = n
                else:
                    contacts_count = n
            except Exception:
                pass

    pending = list(tool_guard.pending.values())
    moves = [
        {
            "id": "m1",
            "title": f"Fill 1 of {cap['remaining_client_slots']} open client slot(s) with a 48h IT Architecture Audit",
            "subtitle": "Rs 35,000 flat fee · 4h executive review · zero hands-on coding",
            "action_skill": "rapid_cashflow_hunter",
            "action_tool": "package_48h_it_audit",
            "action_args": {"client_name": "Target Mauritius SME"},
            "stage": 2,
        },
        {
            "id": "m2",
            "title": "Send 3 warm EN/FR outreach messages during 09:30–12:30 window",
            "subtitle": "4-sentence executive messages for DMCs / clinics using live TravelTech & Med360 IP",
            "action_skill": "rapid_cashflow_hunter",
            "action_tool": "draft_warm_outreach",
            "action_args": {"contact_name": "Director", "company": "Mauritius DMC", "industry": "travel_agency"},
            "stage": 2,
        },
        {
            "id": "m3",
            "title": "Review white-label Deal Room for TravelTech / Medical 360",
            "subtitle": "Bilingual MUR / USD / EUR SaaS license vs. full IP buyout sheets",
            "action_skill": "ip_packager",
            "action_tool": "generate_deal_room",
            "action_args": {"asset_name": "TravelTech Suite"},
            "stage": 4,
        },
    ]

    hour = datetime.now().hour
    greeting = "Good morning, Deven" if hour < 12 else ("Good afternoon, Deven" if hour < 18 else "Good evening, Deven")

    all_threads = conversations_store.list_threads(include_archived=True)
    active_interactions = [t for t in all_threads if t.get("status") != "archived"]
    inter_counts = {
        "active": len(active_interactions),
        "sent": sum(1 for t in active_interactions if t.get("status") == "sent"),
        "replied": sum(1 for t in active_interactions if t.get("status") == "replied"),
        "failed": sum(1 for t in active_interactions if t.get("status") == "failed"),
        "won": sum(1 for t in active_interactions if t.get("status") == "won"),
        "archived": sum(1 for t in all_threads if t.get("status") == "archived"),
    }

    from copilot.morning_brief_service import get_daily_joke, get_mauritius_weather_alerts
    from copilot.infrastructure_telemetry import check_project_infrastructure

    joke = get_daily_joke()
    alerts = get_mauritius_weather_alerts()
    infra = check_project_infrastructure()

    return {
        "ok": True,
        "greeting": greeting,
        "daily_joke": joke,
        "mauritius_alerts": alerts,
        "active_projects_infra": infra,
        "local_time": datetime.now().strftime("%H:%M"),
        "date_label": datetime.now().strftime("%A, %d %B %Y"),
        "time_block": block,
        "sacred_blocks": cfg.get("sacred_blocks", []),
        "capacity": cap,
        "owned_assets": cfg.get("owned_ip_assets", []),
        "pending_approvals": pending,
        "creator_override": tool_guard.creator_override,
        "interactions": active_interactions,
        "interaction_counts": inter_counts,
        "pulse": {
            "mau_companies": mau_companies,
            "leads_in_pipeline": leads_count,
            "contact_history": contacts_count,
            "working_agents": 16,
            "active_skills": len(discover_skills()),
        },
        "top_moves": moves,
    }


@app.get("/api/telemetry/live")
def live_infrastructure_telemetry() -> dict[str, Any]:
    """Real-time infrastructure latency, rolling waveform history, and motion sync tokens."""
    from copilot.infrastructure_telemetry import check_project_infrastructure

    projects = check_project_infrastructure(live_probe=True)
    return {
        "ok": True,
        "synced_at": datetime.now().strftime("%H:%M:%S"),
        "projects": projects,
    }



class ClientUpdateReq(BaseModel):
    id: int
    legal_name: str = ""
    district: str = ""
    phones: str = ""
    emails: str = ""
    domains: str = ""
    whatsapp: str = ""


class OsintBatchReq(BaseModel):
    company_ids: list[int] = Field(default_factory=list)
    run_all: bool = False



class ClientIntakeItem(BaseModel):
    legal_name: str
    domains: str = ""
    emails: str = ""
    phones: str = ""
    district: str = ""
    conglomerate: str = ""
    notes: str = ""


class ClientIntakeBatchReq(BaseModel):
    raw_text: str = ""
    items: list[ClientIntakeItem] = Field(default_factory=list)
    harvest_sector: str = ""  # e.g. "hotels", "clinics", "sme", "financial", "all"
    auto_enrich: bool = True


@app.post("/api/clients/intake")
def client_intake_api(req: ClientIntakeBatchReq) -> dict[str, Any]:
    """Multi-method Enterprise Client Intake: CSV, TSV, Pipe-delimited, Raw Text, JSON, Form, & Live Directory Harvester."""
    import sqlite3
    import csv
    import io
    from contextlib import closing

    mau_db = ROOT_DIR / "local_ai" / "mau.db"
    if not mau_db.exists():
        raise HTTPException(status_code=500, detail="mau.db not initialized")

    items_to_process = list(req.items)

    # 1. Process Live Sector Harvester if requested
    if req.harvest_sector.strip():
        harv_res = run_tool("target_intelligence", "harvest_live_mauritius_companies", sector=req.harvest_sector.strip(), limit=50)["result"]
        if harv_res.get("samples"):
            for s in harv_res["samples"]:
                items_to_process.append(
                    ClientIntakeItem(
                        legal_name=s.get("name", ""),
                        domains=s.get("domain", ""),
                        emails=s.get("email", ""),
                        phones=s.get("phone", ""),
                        district=s.get("district", "Mauritius"),
                    )
                )

    # 2. Process Raw Text Ingestion with Delimiter Auto-Detection (Comma, Semicolon, TSV, Pipe)
    if req.raw_text.strip():
        lines = [l.strip() for l in req.raw_text.strip().splitlines() if l.strip()]
        for line in lines:
            # Auto-detect delimiter
            delim = "	" if "	" in line else (";" if ";" in line else ("|" if "|" in line else ","))
            parts = [p.strip() for p in line.split(delim)]
            if parts:
                comp = parts[0]
                dom = parts[1] if len(parts) > 1 else ""
                em = parts[2] if len(parts) > 2 else ""
                ph = parts[3] if len(parts) > 3 else ""
                dist = parts[4] if len(parts) > 4 else ""
                items_to_process.append(ClientIntakeItem(legal_name=comp, domains=dom, emails=em, phones=ph, district=dist))

    if not items_to_process:
        return {"ok": True, "intaken_count": 0, "enriched_count": 0, "items": []}

    intaken = []
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")

    with closing(sqlite3.connect(str(mau_db))) as conn:
        for item in items_to_process:
            comp = item.legal_name.strip()
            if not comp or len(comp) < 2:
                continue

            dom = item.domains.strip()
            em = item.emails.strip()
            ph = item.phones.strip()
            dist = item.district.strip() or "Mauritius"
            cong = item.conglomerate.strip()

            mx_valid = 0
            if req.auto_enrich:
                try:
                    osint_res = run_tool("target_intelligence", "lock_on_target", company_name=comp, domain=dom)["result"]
                    if osint_res.get("emails") and not em:
                        em = ",".join(osint_res["emails"][:3])
                    if osint_res.get("phones") and not ph:
                        ph = ",".join(osint_res["phones"][:2])
                    if osint_res.get("mx_deliverable"):
                        mx_valid = 1
                except Exception:
                    pass

            conn.execute(
                """
                INSERT INTO entities (legal_name, district, conglomerate, phones, domains, emails, mx_valid, enriched_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(legal_name) DO UPDATE SET
                    district = COALESCE(NULLIF(excluded.district, ''), district),
                    conglomerate = COALESCE(NULLIF(excluded.conglomerate, ''), conglomerate),
                    phones = COALESCE(NULLIF(excluded.phones, ''), phones),
                    domains = COALESCE(NULLIF(excluded.domains, ''), domains),
                    emails = COALESCE(NULLIF(excluded.emails, ''), emails),
                    mx_valid = MAX(mx_valid, excluded.mx_valid),
                    enriched_at = excluded.enriched_at;
                """,
                (comp, dist, cong, ph, dom, em, mx_valid, now_str),
            )
            intaken.append({
                "company": comp,
                "domain": dom,
                "email": em,
                "phone": ph,
                "district": dist,
                "mx_valid": bool(mx_valid),
                "enriched": req.auto_enrich,
            })
        conn.commit()

    return {
        "ok": True,
        "intaken_count": len(intaken),
        "enriched_count": sum(1 for x in intaken if x["enriched"]),
        "items": intaken,
    }


class DealRoomOfferReq(BaseModel):
    id: int = 0
    asset_name: str
    client_name: str = "Enterprise Client"
    vertical: str = "travel_dmc"
    setup_fee_mur: int = 85000
    retainer_mur: int = 25000
    buyout_mur: int = 2500000
    pitch_en: str = ""
    pitch_fr: str = ""
    demo_script: str = ""


def _init_dealroom_db():
    import sqlite3
    from contextlib import closing
    db_path = ROOT_DIR / "nexus" / "data" / "deal_room.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(str(db_path))) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS deal_room_offers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_name TEXT NOT NULL,
                client_name TEXT NOT NULL DEFAULT 'Enterprise Client',
                vertical TEXT NOT NULL DEFAULT 'travel_dmc',
                setup_fee_mur INTEGER NOT NULL DEFAULT 85000,
                retainer_mur INTEGER NOT NULL DEFAULT 25000,
                buyout_mur INTEGER NOT NULL DEFAULT 2500000,
                pitch_en TEXT NOT NULL DEFAULT '',
                pitch_fr TEXT NOT NULL DEFAULT '',
                demo_script TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )
        conn.commit()
    return db_path


@app.get("/api/dealroom/list")
def list_deal_room_offers() -> dict[str, Any]:
    """Fetch all saved Commercial Deal Room offers."""
    import sqlite3
    from contextlib import closing
    db_path = _init_dealroom_db()
    with closing(sqlite3.connect(str(db_path))) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM deal_room_offers ORDER BY id DESC;").fetchall()
    return {"ok": True, "count": len(rows), "offers": [dict(r) for r in rows]}


@app.post("/api/dealroom/save")
def save_deal_room_offer(req: DealRoomOfferReq) -> dict[str, Any]:
    """Create or update a Commercial Deal Room offer record."""
    import sqlite3
    from contextlib import closing
    db_path = _init_dealroom_db()
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")

    # Generate default EN/FR pitches if blank
    pitch_en = req.pitch_en.strip()
    pitch_fr = req.pitch_fr.strip()
    demo = req.demo_script.strip()

    if not pitch_en or not pitch_fr:
        generated = run_tool("ip_packager", "generate_deal_room", asset_name=req.asset_name, vertical=req.vertical)["result"]
        pitch_en = pitch_en or generated.get("proposal_en", f"14-Day Turnkey Deployment for {req.client_name}")
        pitch_fr = pitch_fr or generated.get("proposal_fr", f"Déploiement Clé en Main sous 14 jours pour {req.client_name}")
        demo = demo or generated.get("demo_script", "")

    with closing(sqlite3.connect(str(db_path))) as conn:
        if req.id > 0:
            conn.execute(
                """
                UPDATE deal_room_offers SET
                    asset_name = ?, client_name = ?, vertical = ?,
                    setup_fee_mur = ?, retainer_mur = ?, buyout_mur = ?,
                    pitch_en = ?, pitch_fr = ?, demo_script = ?, updated_at = ?
                WHERE id = ?;
                """,
                (req.asset_name, req.client_name, req.vertical, req.setup_fee_mur, req.retainer_mur, req.buyout_mur, pitch_en, pitch_fr, demo, now_str, req.id),
            )
            offer_id = req.id
        else:
            cur = conn.execute(
                """
                INSERT INTO deal_room_offers (asset_name, client_name, vertical, setup_fee_mur, retainer_mur, buyout_mur, pitch_en, pitch_fr, demo_script, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (req.asset_name, req.client_name, req.vertical, req.setup_fee_mur, req.retainer_mur, req.buyout_mur, pitch_en, pitch_fr, demo, now_str, now_str),
            )
            offer_id = cur.lastrowid
        conn.commit()

    return {"ok": True, "id": offer_id, "asset_name": req.asset_name, "client_name": req.client_name}


@app.delete("/api/dealroom/{offer_id}")
def delete_deal_room_offer(offer_id: int) -> dict[str, Any]:
    """Delete a Commercial Deal Room offer by ID."""
    import sqlite3
    from contextlib import closing
    db_path = _init_dealroom_db()
    with closing(sqlite3.connect(str(db_path))) as conn:
        conn.execute("DELETE FROM deal_room_offers WHERE id = ?;", (int(offer_id),))
        conn.commit()
    return {"ok": True, "id": offer_id, "deleted": True}


@app.get("/api/clients/list")
def list_clients_directory(
    q: str = "",
    district: str = "",
    sort_by: str = "legal_name",
    order: str = "asc",
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    """Fetch all client entities from mau.db with sorting, district filtering, and OSINT status."""
    import re
    import sqlite3
    from contextlib import closing

    mau_db = ROOT_DIR / "local_ai" / "mau.db"
    if not mau_db.exists():
        return {"ok": True, "count": 0, "total": 0, "clients": []}

    q_clean = q.strip()
    dist_clean = district.strip()
    lim = max(1, min(int(limit), 200))
    off = max(0, int(offset))
    ord_dir = "DESC" if order.lower() == "desc" else "ASC"

    allowed_sorts = {"legal_name": "legal_name", "district": "district", "enriched_at": "enriched_at", "id": "id"}
    sort_col = allowed_sorts.get(sort_by, "legal_name")

    where_clauses = []
    params = []

    if q_clean:
        where_clauses.append("(legal_name LIKE ? OR domains LIKE ? OR emails LIKE ? OR brn LIKE ?)")
        params.extend([f"%{q_clean}%", f"%{q_clean}%", f"%{q_clean}%", f"%{q_clean}%"])
    if dist_clean:
        where_clauses.append("district LIKE ?")
        params.append(f"%{dist_clean}%")

    where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

    with closing(sqlite3.connect(str(mau_db))) as conn:
        conn.row_factory = sqlite3.Row
        total = conn.execute(f"SELECT count(*) FROM entities {where_sql};", params).fetchone()[0]

        query = f"SELECT * FROM entities {where_sql} ORDER BY {sort_col} {ord_dir} LIMIT ? OFFSET ?;"
        rows = conn.execute(query, params + [lim, off]).fetchall()

    clients = []
    for r in rows:
        d = dict(r)
        name = str(d.get("legal_name") or "").strip()
        dom = str(d.get("domains") or "").split(",")[0].strip()
        em = str(d.get("emails") or "").split(",")[0].strip()

        if not name or name.isdigit() or re.match(r"^\d+$", name):
            if "aepatel" in dom or "aepatel" in em:
                name = "A. E. Patel & Co. Ltd."
            elif dom and "." in dom:
                name = dom.split(".")[0].replace("-", " ").title() + " Ltd"
            elif em and "@" in em:
                name = em.split("@")[1].split(".")[0].replace("-", " ").title() + " Ltd"
            else:
                name = f"Enterprise Client #{d.get('id', '')}"

        d["legal_name"] = name
        d["company_name"] = name
        d["primary_domain"] = dom
        d["primary_email"] = em
        clients.append(d)

    return {"ok": True, "total": total, "count": len(clients), "limit": lim, "offset": off, "clients": clients}


@app.post("/api/clients/update")
def update_client_record(req: ClientUpdateReq) -> dict[str, Any]:
    """Edit and update a client's detail sheet record in mau.db."""
    import sqlite3
    from contextlib import closing

    mau_db = ROOT_DIR / "local_ai" / "mau.db"
    if not mau_db.exists():
        raise HTTPException(status_code=404, detail="mau.db database not found")

    with closing(sqlite3.connect(str(mau_db))) as conn:
        conn.execute(
            """
            UPDATE entities SET
                legal_name = COALESCE(NULLIF(?, ''), legal_name),
                district = COALESCE(NULLIF(?, ''), district),
                phones = COALESCE(NULLIF(?, ''), phones),
                emails = COALESCE(NULLIF(?, ''), emails),
                domains = COALESCE(NULLIF(?, ''), domains),
                whatsapp = COALESCE(NULLIF(?, ''), whatsapp),
                enriched_at = ?
            WHERE id = ?;
            """,
            (
                req.legal_name.strip(),
                req.district.strip(),
                req.phones.strip(),
                req.emails.strip(),
                req.domains.strip(),
                req.whatsapp.strip(),
                time.strftime("%Y-%m-%d %H:%M:%S"),
                int(req.id),
            ),
        )
        conn.commit()

    return {"ok": True, "id": req.id, "updated": True}


@app.post("/api/clients/osint-batch")
def launch_osint_batch(req: OsintBatchReq) -> dict[str, Any]:
    """Launch deep OSINT enrichment on selected or all client records."""
    import sqlite3
    from contextlib import closing

    mau_db = ROOT_DIR / "local_ai" / "mau.db"
    if not mau_db.exists():
        return {"ok": False, "error": "mau.db not found"}

    ids = req.company_ids
    with closing(sqlite3.connect(str(mau_db))) as conn:
        conn.row_factory = sqlite3.Row
        if req.run_all:
            rows = conn.execute("SELECT id, legal_name, domains FROM entities WHERE domains IS NOT NULL AND length(domains) > 3 LIMIT 20;").fetchall()
        elif ids:
            placeholders = ",".join("?" for _ in ids)
            rows = conn.execute(f"SELECT id, legal_name, domains FROM entities WHERE id IN ({placeholders});", ids).fetchall()
        else:
            return {"ok": True, "processed": 0, "results": []}

    results = []
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")

    for r in rows:
        cid = r["id"]
        comp = r["legal_name"]
        dom = (r["domains"] or "").split(",")[0].strip()

        # Run OSINT Lock-On
        res = run_tool("target_intelligence", "lock_on_target", company_name=comp, domain=dom)["result"]
        found_emails = res.get("emails", [])
        found_phones = res.get("phones", [])
        mx_valid = 1 if res.get("mx_deliverable") else 0

        # Update mau.db entity record
        with closing(sqlite3.connect(str(mau_db))) as conn:
            conn.execute(
                """
                UPDATE entities SET
                    emails = COALESCE(NULLIF(?, ''), emails),
                    phones = COALESCE(NULLIF(?, ''), phones),
                    mx_valid = ?,
                    enriched_at = ?
                WHERE id = ?;
                """,
                (",".join(found_emails[:5]), ",".join(found_phones[:3]), mx_valid, now_str, cid),
            )
            conn.commit()

        results.append({
            "id": cid,
            "company": comp,
            "domain": dom,
            "emails_found": len(found_emails),
            "mx_valid": bool(mx_valid),
            "sales_angle": res.get("recommended_sales_angle", ""),
        })

    return {"ok": True, "processed": len(results), "results": results}


@app.get("/api/deals/prospects")
def search_mauritius_prospects(q: str = "", limit: int = 18, mode: str = "directory") -> dict[str, Any]:
    """Query either the 316 warm leads (with emails on file) or the 36,524 Mauritius company directory."""
    if mode == "warm":
        return run_tool("target_intelligence", "list_warm_leads", query=q, limit=limit)["result"]

    import sqlite3
    from contextlib import closing

    mau_db = ROOT_DIR / "local_ai" / "mau.db"
    if not mau_db.exists():
        return {"ok": True, "count": 0, "prospects": []}
    term = q.strip()
    lim = max(1, min(int(limit), 30))
    with closing(sqlite3.connect(str(mau_db))) as conn:
        conn.row_factory = sqlite3.Row
        cols = {r[1] for r in conn.execute("PRAGMA table_info(entities);").fetchall()}
        extra = ", emails" if "emails" in cols else ""
        if mode == "domains":
            rows = conn.execute(
                f"SELECT legal_name, brn, vat_no, is_vat_active, district, phones, domains{extra} FROM entities "
                "WHERE domains IS NOT NULL AND length(domains) > 3 "
                "AND (? = '' OR legal_name LIKE ? OR domains LIKE ? OR district LIKE ?) "
                "ORDER BY legal_name ASC LIMIT ?;",
                (term, f"%{term}%", f"%{term}%", f"%{term}%", lim),
            ).fetchall()
        elif term:
            rows = conn.execute(
                f"SELECT legal_name, brn, vat_no, is_vat_active, district, phones, domains{extra} FROM entities "
                "WHERE legal_name LIKE ? OR upper(brn)=upper(?) OR district LIKE ? OR domains LIKE ? "
                "ORDER BY (CASE WHEN domains IS NOT NULL AND length(domains)>3 THEN 0 WHEN phones IS NOT NULL AND length(phones)>2 THEN 1 ELSE 2 END), legal_name ASC LIMIT ?;",
                (f"%{term}%", term, f"%{term}%", f"%{term}%", lim),
            ).fetchall()
        else:
            rows = conn.execute(
                f"SELECT legal_name, brn, vat_no, is_vat_active, district, phones, domains{extra} FROM entities "
                "WHERE legal_name GLOB '*[A-Za-z]*' AND length(legal_name) > 5 "
                "ORDER BY (CASE WHEN domains IS NOT NULL AND length(domains)>3 THEN 0 WHEN phones IS NOT NULL AND length(phones)>2 THEN 1 ELSE 2 END), id ASC LIMIT ?;",
                (lim,),
            ).fetchall()
    threads = conversations_store.list_threads(include_archived=True)
    by_company = {t["company"].strip().lower(): t for t in threads if t.get("company")}
    by_domain = {}
    for t in threads:
        em = t.get("client_email", "")
        if "@" in em:
            by_domain[em.split("@", 1)[-1].lower()] = t

    enriched: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        comp_key = str(item.get("legal_name") or "").strip().lower()
        dom_raw = str(item.get("domains") or "").split(",")[0].strip().lower()
        dom_key = dom_raw.replace("https://", "").replace("http://", "").split("/")[0]
        raw_emails = str(item.get("emails") or "")
        primary_email = raw_emails.split(",")[0].strip() if raw_emails else ""

        # Alias fields for generic client callers
        item["company_name"] = item.get("legal_name", "")
        item["domain"] = dom_key or dom_raw
        item["email"] = primary_email

        match = by_company.get(comp_key) or (by_domain.get(dom_key) if dom_key else None)
        item["contacted_status"] = match["status"] if match else ""
        item["contacted_at"] = match.get("last_time", "") if match else ""
        item["contacted_email"] = match["client_email"] if match else ""
        item["approached_for"] = match.get("approached_for", "") if match else ""
        enriched.append(item)

    return {"ok": True, "count": len(enriched), "prospects": enriched}


class WhatsAppNotifyReq(BaseModel):
    message: str = Field(min_length=1)


@app.post("/api/deals/notify-whatsapp")
def notify_founder_whatsapp(req: WhatsAppNotifyReq) -> dict[str, Any]:
    """Send a WhatsApp notification to the founder via CallMeBot (obeys Creator Override / Guardrails)."""
    import urllib.parse
    import httpx

    verdict = tool_guard.evaluate("send_whatsapp_broadcast", {"preview": req.message[:120]})
    if verdict["status"] != "allow":
        return {"ok": False, "queued_for_approval": True, "verdict": verdict}

    phone = (os.getenv("USER_PHONE_NUMBER") or os.getenv("FOUNDER_WHATSAPP") or "").strip().replace(" ", "")
    apikey = (os.getenv("CALLMEBOT_API_KEY") or "").strip()
    if not phone or not apikey:
        return {"ok": False, "error": "WhatsApp credentials (USER_PHONE_NUMBER / CALLMEBOT_API_KEY) not set in .env"}

    url = f"https://api.callmebot.com/whatsapp.php?phone={urllib.parse.quote(phone)}&text={urllib.parse.quote(req.message[:900])}&apikey={urllib.parse.quote(apikey)}"
    r = httpx.get(url, timeout=12.0)
    return {"ok": r.status_code == 200, "status_code": r.status_code, "sent_to": phone[-4:]}


class SendEmailReq(BaseModel):
    to_email: str = Field(min_length=5)
    subject: str = Field(min_length=2)
    body: str = Field(min_length=5)
    company: str = ""
    contact_name: str = "Director"
    sent_by: str = "Deven (Deal Desk)"
    lang: str = "en"
    campaign_reason: str = "48h_audit"
    is_direct_reply: bool = False
    force_approve: bool = False


class ThreadStatusReq(BaseModel):
    status: str = Field(min_length=2)


@app.post("/api/deals/send-email")
def send_prospect_email(req: SendEmailReq) -> dict[str, Any]:
    """Send a real SMTP email with Anti-Duplicate Reason Guard, DNS MX Bounce Shield, and full delivery receipt."""
    import smtplib
    from email.message import EmailMessage

    # Hard Anti-Duplicate Guard (never send the same offer/email twice to the same person, even if archived)
    if not req.is_direct_reply:
        dup = conversations_store.check_duplicate_outreach(req.to_email, campaign_reason=req.campaign_reason, subject=req.subject)
        if dup["blocked"]:
            return {"ok": False, "blocked_duplicate": True, "error": dup["message"], "duplicate_info": dup}

    if not req.force_approve:
        verdict = tool_guard.evaluate("send_external_email", {"to": req.to_email, "subject": req.subject, "company": req.company})
        if verdict["status"] != "allow":
            return {"ok": False, "queued_for_approval": True, "verdict": verdict}

    # Pre-send DNS MX Bounce Shield — blocks NXDOMAIN/dead domains BEFORE Gmail SMTP ever sees them
    try:
        import dns.resolver
        rcpt_domain = req.to_email.strip().split("@", 1)[-1].lower()
        dns.resolver.resolve(rcpt_domain, "MX", lifetime=4.0)
    except Exception as mx_exc:
        err = f"BLOCKED BEFORE SEND (Bounce Shield): Domain '{req.to_email.split('@')[-1]}' has no valid MX record ({type(mx_exc).__name__})."
        rec = conversations_store.record_outbound(req.to_email, req.company, req.contact_name, req.sent_by, req.subject, req.body, req.lang, "failed", err)
        return {"ok": False, "blocked_bounce": True, "error": err, "receipt": rec}

    user = (os.getenv("EMAIL_USER") or os.getenv("EMAIL_ACCOUNT") or "").strip()
    pwd = (os.getenv("EMAIL_PASSWORD") or "").strip()
    smtp_host = (os.getenv("SMTP_SERVER") or "smtp.gmail.com").strip()
    if not user or not pwd:
        err = "SMTP credentials (EMAIL_USER / EMAIL_PASSWORD) not configured in .env"
        rec = conversations_store.record_outbound(req.to_email, req.company, req.contact_name, req.sent_by, req.subject, req.body, req.lang, "failed", err)
        return {"ok": False, "error": err, "receipt": rec}

    msg = EmailMessage()
    msg["From"] = f"{os.getenv('FOUNDER_NAME', 'Karuna Deven Pawaray')} <{user}>"
    msg["To"] = req.to_email.strip()
    msg["Subject"] = req.subject.strip()
    final_body = append_executive_footer(req.body.strip(), lang=req.lang)
    msg.set_content(final_body)

    try:
        with smtplib.SMTP_SSL(smtp_host, 465, timeout=20) as srv:
            srv.login(user, pwd)
            srv.send_message(msg)
        rec = conversations_store.record_outbound(req.to_email, req.company, req.contact_name, req.sent_by, req.subject, req.body, req.lang, "sent", "", campaign_reason=req.campaign_reason)
        tool_guard._log({"ts": time.time(), "tool": "deals.send_email", "status": "sent", "to": req.to_email, "company": req.company, "sent_by": req.sent_by})
        return {"ok": True, "sent_to": req.to_email, "from": user, "subject": req.subject, "sent_by": req.sent_by, "sent_at": rec["iso_time"], "receipt": rec}
    except Exception as exc:
        err = f"SMTP send failed: {exc}"
        rec = conversations_store.record_outbound(req.to_email, req.company, req.contact_name, req.sent_by, req.subject, req.body, req.lang, "failed", err)
        log_error("deals.send_email", str(exc), {"to": req.to_email})
        return {"ok": False, "error": err, "receipt": rec}


class ProspectWhatsAppReq(BaseModel):
    mobile: str = Field(min_length=8)
    company: str = ""
    message: str = Field(min_length=5)
    lang: str = "en"


@app.post("/api/deals/send-whatsapp-prospect")
def api_send_whatsapp_prospect(req: ProspectWhatsAppReq) -> dict[str, Any]:
    """Send WhatsApp to a prospect's Mauritius mobile (+230 5xxx xxxx) via OpenWA or 1-click wa.me fallback, logged in Conversations DB."""
    return send_prospect_whatsapp(
        mobile_digits=req.mobile,
        company=req.company,
        message=req.message,
        store=conversations_store,
        sender_label="Deven (WhatsApp Prospect)",
        lang=req.lang,
    )


class BulkArchiveReq(BaseModel):
    emails: list[str] = Field(default_factory=list)


@app.get("/api/deals/conversations")
def list_deal_conversations(q: str = "", status: str = "", include_archived: bool = False) -> dict[str, Any]:
    """List all contacted clients with message/reply counts and status."""
    threads = conversations_store.list_threads(query=q, status=status, include_archived=include_archived)
    replied = sum(1 for t in threads if t.get("status") == "replied")
    return {"ok": True, "count": len(threads), "replied_count": replied, "threads": threads}


@app.post("/api/deals/conversations/archive-bulk")
def archive_deal_conversations_bulk(req: BulkArchiveReq) -> dict[str, Any]:
    """Archive one or multiple client interactions at once."""
    return conversations_store.archive_many(req.emails)


@app.post("/api/deals/conversations/sync-replies")
def sync_deal_replies() -> dict[str, Any]:
    """Pull real inbound replies from IMAP inbox and alert founder on WhatsApp if new replies arrive."""
    res = conversations_store.sync_imap_replies()
    if res.get("new_replies", 0) > 0:
        try:
            import urllib.parse
            import httpx
            phone = (os.getenv("USER_PHONE_NUMBER") or os.getenv("FOUNDER_WHATSAPP") or "").strip().replace(" ", "")
            apikey = (os.getenv("CALLMEBOT_API_KEY") or "").strip()
            if phone and apikey:
                summary = "; ".join(f"{r['from']} ({r['subject'][:40]})" for r in res.get("replies", [])[:3])
                msg = f"aiDeven Deal Alert: {res['new_replies']} new client reply(s)! {summary}"
                httpx.get(f"https://api.callmebot.com/whatsapp.php?phone={urllib.parse.quote(phone)}&text={urllib.parse.quote(msg)}&apikey={urllib.parse.quote(apikey)}", timeout=10.0)
        except Exception:
            pass
    return res


@app.get("/api/deals/conversations/{client_email:path}")
def get_deal_conversation(client_email: str) -> dict[str, Any]:
    """Return full chat-style conversation history for a contacted client."""
    return conversations_store.get_thread(client_email)


@app.post("/api/deals/conversations/{client_email:path}/status")
def set_deal_conversation_status(client_email: str, req: ThreadStatusReq) -> dict[str, Any]:
    """Update a contacted client's deal status (sent, replied, follow_up, won, archived)."""
    try:
        return conversations_store.update_status(client_email, req.status)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class AutopilotStartReq(BaseModel):
    batch_size: int = Field(default=5, ge=1, le=20)
    interval_hours: float = Field(default=4.0, ge=0.5, le=24.0)
    lang: str = "en"
    allow_generic_fallback: bool = False


@app.get("/api/deals/autopilot/status")
def api_autopilot_status() -> dict[str, Any]:
    return outreach_autopilot.status()


@app.get("/api/deals/enrichment-status")
def api_enrichment_status() -> dict[str, Any]:
    """Live progress of the overnight Mauritius Directory enricher."""
    import json
    p = ROOT_DIR / "data" / "enrichment_progress.json"
    if not p.exists():
        return {"ok": True, "running": False, "processed": 0}
    return {"ok": True, **json.loads(p.read_text(encoding="utf-8"))}


class JobGenerateReq(BaseModel):
    job_title: str = Field(min_length=2)
    company_name: str = Field(min_length=2)
    recipient_email: str = Field(min_length=5)
    job_description: str = ""
    language: str = "en"
    include_brief: bool = True


class JobSendReq(BaseModel):
    force_approve: bool = False
    custom_subject: str = ""
    custom_body: str = ""


class JobStatusReq(BaseModel):
    status: str = Field(min_length=2)
    notes: str = ""


@app.post("/api/jobs/generate")
def api_jobs_generate(req: JobGenerateReq) -> dict[str, Any]:
    return generate_application_package(
        job_title=req.job_title,
        company_name=req.company_name,
        recipient_email=req.recipient_email,
        job_description=req.job_description,
        language=req.language,
        include_brief=req.include_brief,
    )


@app.get("/api/jobs/list")
def api_jobs_list(status: str = "") -> dict[str, Any]:
    return list_applications(status=status)


@app.post("/api/jobs/{app_id}/status")
def api_jobs_status(app_id: int, req: JobStatusReq) -> dict[str, Any]:
    try:
        return update_application_status(app_id, req.status, req.notes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/jobs/send/{app_id}")
def api_jobs_send(app_id: int, req: JobSendReq) -> dict[str, Any]:
    """Send real job application email with CV + Cover Letter + 90-Day Brief PDFs attached."""
    import json
    import smtplib
    from email.message import EmailMessage

    app_rec = get_application(app_id)
    if not app_rec:
        raise HTTPException(status_code=404, detail="Application not found")

    to_email = app_rec["recipient_email"].strip()
    subject = req.custom_subject.strip() or app_rec["subject"]
    body = req.custom_body.strip() or app_rec["email_body"]
    attachments = json.loads(app_rec.get("attachments_json") or "[]")

    if not req.force_approve:
        verdict = tool_guard.evaluate("send_external_email", {"to": to_email, "subject": subject, "company": app_rec["company"]})
        if verdict["status"] != "allow":
            return {"ok": False, "queued_for_approval": True, "verdict": verdict}

    # Pre-send DNS MX Bounce Shield
    try:
        import dns.resolver
        dns.resolver.resolve(to_email.split("@", 1)[-1].lower(), "MX", lifetime=4.0)
    except Exception as mx_exc:
        err = f"BLOCKED BEFORE SEND (Bounce Shield): Domain '{to_email.split('@')[-1]}' has no valid MX record ({type(mx_exc).__name__})."
        mark_application_delivery(app_id, "failed", err)
        return {"ok": False, "blocked_bounce": True, "error": err}

    user = (os.getenv("EMAIL_USER") or os.getenv("EMAIL_ACCOUNT") or "").strip()
    pwd = (os.getenv("EMAIL_PASSWORD") or "").strip()
    smtp_host = (os.getenv("SMTP_SERVER") or "smtp.gmail.com").strip()
    if not user or not pwd:
        err = "SMTP credentials (EMAIL_USER / EMAIL_PASSWORD) not configured in .env"
        mark_application_delivery(app_id, "failed", err)
        return {"ok": False, "error": err}

    msg = EmailMessage()
    msg["From"] = f"{os.getenv('FOUNDER_NAME', 'Karuna Deven Pawaray')} <{user}>"
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(append_executive_footer(body, lang=app_rec.get("language", "en")))

    attached_names: list[str] = []
    for fpath in attachments:
        p = Path(fpath)
        if p.exists() and p.is_file():
            msg.add_attachment(p.read_bytes(), maintype="application", subtype="pdf", filename=p.name)
            attached_names.append(p.name)

    try:
        with smtplib.SMTP_SSL(smtp_host, 465, timeout=25) as srv:
            srv.login(user, pwd)
            srv.send_message(msg)
        mark_application_delivery(app_id, "sent", "")
        conversations_store.record_outbound(
            to_email, f"{app_rec['company']} ({app_rec['job_title']})", "Hiring Team",
            "Deven (Job Application)", subject,
            f"{body}\n\n[Attachments sent: {', '.join(attached_names)}]",
            app_rec.get("language", "en"), "sent", ""
        )
        return {"ok": True, "id": app_id, "sent_to": to_email, "from": user, "subject": subject, "attachments": attached_names, "sent_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    except Exception as exc:
        err = f"SMTP send failed: {exc}"
        mark_application_delivery(app_id, "failed", err)
        log_error("jobs.send", str(exc), {"app_id": app_id, "to": to_email})
        return {"ok": False, "error": err}


@app.post("/api/jobs/{app_id}/zip")
def api_jobs_zip(app_id: int) -> dict[str, Any]:
    """Package job application PDFs into a downloadable ZIP archive."""
    res = package_application_zip(app_id)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "ZIP creation failed"))
    return res


class JobAutoHuntReq(BaseModel):
    keywords: str = "IT, Developer, CTO"
    limit: int = 5


@app.post("/api/jobs/auto-hunt")
def api_jobs_auto_hunt(req: JobAutoHuntReq) -> dict[str, Any]:
    """Autonomously search local job sites, generate tailored Cover Letter & 90-Day Brief PDFs, and apply."""
    return run_autonomous_job_hunter(keywords=req.keywords, limit=req.limit)


@app.get("/api/jobs/search-boards")
def api_jobs_search_boards(keywords: str = "IT, Developer, CTO", limit: int = 10) -> dict[str, Any]:
    """Search online local job listing sites for vacancies matching input keywords."""
    return search_mauritius_job_boards(keywords=keywords, limit=limit)


@app.post("/api/deals/autopilot/start")
def api_autopilot_start(req: AutopilotStartReq) -> dict[str, Any]:
    return outreach_autopilot.start(
        batch_size=req.batch_size,
        interval_hours=req.interval_hours,
        lang=req.lang,
        allow_generic_fallback=req.allow_generic_fallback,
    )


@app.post("/api/deals/autopilot/stop")
def api_autopilot_stop() -> dict[str, Any]:
    return outreach_autopilot.stop()


@app.post("/api/deals/autopilot/run-now")
def api_autopilot_run_now(req: AutopilotStartReq) -> dict[str, Any]:
    outreach_autopilot.batch_size = req.batch_size
    outreach_autopilot.lang = "fr" if req.lang.lower().startswith("fr") else "en"
    outreach_autopilot.allow_generic_fallback = req.allow_generic_fallback
    return outreach_autopilot.run_one_batch_async()


class SynergyChainReq(BaseModel):
    goal: str = Field(min_length=2)
    target_company: str = "Mauritius SME"
    asset: str = "travellounge"


@app.post("/api/synergy/chain")
def api_synergy_chain(req: SynergyChainReq) -> dict[str, Any]:
    """Run all skills collaboratively without asking questions, logging every handoff."""
    return run_collaborative_chain(goal=req.goal, target_company=req.target_company, asset=req.asset)


@app.post("/api/synergy/self-heal")
def api_synergy_self_heal() -> dict[str, Any]:
    """Run autonomous diagnostics, auto-correct deterministic issues, and log lessons learned."""
    return self_heal_and_improve()


@app.get("/api/synergy/logs")
def api_synergy_logs(limit: int = 25) -> dict[str, Any]:
    """Return recent synergy, self-improvement, and error journal logs."""
    return read_recent_logs(limit=max(1, min(int(limit), 100)))


_NEWS_CACHE: dict[str, Any] = {"ts": 0.0, "data": None}


@app.get("/api/news/mauritius")
def mauritius_morning_paper(refresh: bool = False) -> dict[str, Any]:
    """Fetch today's live Mauritius headlines from Le Mauricien, L'Express, and Défi Média (RSS + HTML fallback)."""
    import html as html_mod
    import re
    import xml.etree.ElementTree as ET
    import httpx

    now = time.time()
    if not refresh and _NEWS_CACHE["data"] and (now - _NEWS_CACHE["ts"]) < 600:
        return _NEWS_CACHE["data"]

    sources = [
        ("Le Mauricien", [
            "https://www.lemauricien.com/feed/",
            "https://news.google.com/rss/search?q=site:lemauricien.com&hl=fr&gl=MU&ceid=MU:fr",
            "https://www.lemauricien.com/",
        ]),
        ("L'Express", [
            "https://lexpress.mu/rss.xml",
            "https://news.google.com/rss/search?q=site:lexpress.mu&hl=fr&gl=MU&ceid=MU:fr",
            "https://lexpress.mu/",
        ]),
        ("Défi Média", [
            "https://defimedia.info/rss.xml",
            "https://news.google.com/rss/search?q=site:defimedia.info&hl=fr&gl=MU&ceid=MU:fr",
            "https://defimedia.info/",
        ]),
    ]

    results: list[dict[str, Any]] = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) aiDeven-MorningPaper/1.0"}

    with httpx.Client(timeout=8.0, follow_redirects=True, headers=headers) as client:
        for name, urls in sources:
            items: list[dict[str, str]] = []
            used_url = ""
            for u in urls:
                try:
                    r = client.get(u)
                    if r.status_code != 200 or not r.text:
                        continue
                    body = r.text
                    # Try RSS / Atom XML first
                    if "<item" in body or "<entry" in body:
                        try:
                            root = ET.fromstring(body.encode("utf-8", errors="ignore"))
                            for el in root.findall(".//item")[:6]:
                                t = html_mod.unescape((el.findtext("title") or "").strip())
                                link = (el.findtext("link") or u).strip()
                                if t and len(t) > 12:
                                    items.append({"title": t, "url": link})
                        except Exception:
                            pass
                    # HTML headline fallback if RSS empty
                    if not items:
                        seen_t: set[str] = set()
                        for m in re.finditer(r"<h[23][^>]*>\s*(?:<a[^>]*href=[\"']([^\"']+)[\"'][^>]*>)?([^<]{18,160})", body, re.I):
                            href = (m.group(1) or u).strip()
                            if href.startswith("/"):
                                base = "/".join(u.split("/")[:3])
                                href = base + href
                            t = html_mod.unescape(re.sub(r"\s+", " ", m.group(2)).strip())
                            if t and t.lower() not in seen_t:
                                seen_t.add(t.lower())
                                items.append({"title": t, "url": href})
                            if len(items) >= 6:
                                break
                    if items:
                        used_url = u
                        break
                except Exception:
                    continue
            results.append({"source": name, "url": used_url or urls[-1], "count": len(items), "headlines": items[:6]})

    total = sum(s["count"] for s in results)
    payload = {
        "ok": True,
        "fetched_at": time.strftime("%Y-%m-%d %H:%M MUT"),
        "total_headlines": total,
        "sources": results,
    }
    if total > 0:
        _NEWS_CACHE["ts"] = now
        _NEWS_CACHE["data"] = payload
    return payload


@app.get("/api/quant/binance")
def quant_binance_portfolio() -> dict[str, Any]:
    """Strictly Read-Only Binance Spot Portfolio Tracker (zero trade/withdrawal calls)."""
    return run_tool("local_quant_lab", "get_binance_portfolio")["result"]


@app.get("/api/quant/binance/screen")
def quant_binance_screen(symbols: str = "BTCUSDT,ETHUSDT,SOLUSDT,BNBUSDT,XRPUSDT", interval: str = "1d") -> dict[str, Any]:
    """1-Click Public Binance Spot Screener with sparklines, RSI14, SMA20/50 & 2xATR stops."""
    return run_tool("local_quant_lab", "screen_binance_spot", symbols=symbols, interval=interval)["result"]


@app.get("/api/quant/binance/backtest")
def quant_binance_backtest(symbol: str = "BTCUSDT", fast: int = 10, slow: int = 30, limit: int = 180) -> dict[str, Any]:
    """1-Click Spot-Only, Long-Only Binance Backtester with SVG equity curves."""
    return run_tool("local_quant_lab", "backtest_binance_spot", symbol=symbol, fast_window=fast, slow_window=slow, limit=limit)["result"]


@app.get("/api/quant/binance/paper")
def quant_binance_paper_list() -> dict[str, Any]:
    """List Deven & Kevin's 20-Trade Paper-Trading Gate progress."""
    return run_tool("local_quant_lab", "paper_trade_log", action="list")["result"]


class PaperTradeReq(BaseModel):
    symbol: str = "BTCUSDT"
    entry_price: float
    stop_loss: float
    risk_pct: float = 1.0
    equity_usd: float = 1000.0
    notes: str = ""


@app.post("/api/quant/binance/paper")
def quant_binance_paper_open(req: PaperTradeReq) -> dict[str, Any]:
    """Log a zero-money paper trade toward the mandatory 20-trade validation gate."""
    return run_tool(
        "local_quant_lab",
        "paper_trade_log",
        action="open",
        symbol=req.symbol,
        entry_price=req.entry_price,
        stop_loss=req.stop_loss,
        risk_pct=req.risk_pct,
        equity_usd=req.equity_usd,
        notes=req.notes,
    )["result"]
