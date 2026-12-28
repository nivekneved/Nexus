"""
Morning Brief, Mauritius Morning Paper, RAG Search, Kreol & Copilot Skills/Models/Chat API Router.
"""
from __future__ import annotations
import logging

import html as html_mod
import inspect
import json
import threading
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from nexus.data import ops_repo

from copilot.deven_mind import audit_deven_alignment
from copilot.runtime import (
    auto_route_skill,
    chat_gemini,
    chat_ollama,
    discover_skills,
    format_model_label,
    get_installed_models_catalog,
    get_selected_ollama_model,
    is_sovereign_local_only,
    resolve_best_ollama_model,
    run_tool,
    set_selected_ollama_model,
)
from copilot.synergy_engine import log_error
from nexus.core.artex_guard import LLMProfile
from skills.kreol_morisien.tools import ground_kreol_context, is_kreol_text, kreol_stats, lookup_kreol

PLATFORM_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = PLATFORM_DIR.parent

router = APIRouter(tags=["copilot-brief"])

_NEWS_CACHE: dict[str, Any] = {"ts": 0.0, "data": None}
_NEWS_LOCK = threading.Lock()


class ToolRunReq(BaseModel):
    args: dict[str, Any] = Field(default_factory=dict)


class ChatReq(BaseModel):
    prompt: str = Field(min_length=1)
    provider: str = Field(default="auto", pattern="^(auto|gemini|ollama)$")
    model: str | None = None
    mode: str = Field(default="smart", pattern="^(fast|smart)$")


class ModelSelectReq(BaseModel):
    model: str = ""


@router.get("/api/copilot/models")
def api_list_local_models() -> dict[str, Any]:
    """List locally installed Ollama models with human-readable labels."""
    models = get_installed_models_catalog()
    active = get_selected_ollama_model() or resolve_best_ollama_model()
    return {
        "ok": True,
        "models": models,
        "selected_model": active,
        "selected_label": format_model_label(active),
    }


@router.post("/api/copilot/models/select")
def api_select_local_model(req: ModelSelectReq) -> dict[str, Any]:
    """Select active local Ollama model from the UI dropdown."""
    chosen = set_selected_ollama_model(req.model)
    resolved = chosen or resolve_best_ollama_model()
    return {
        "ok": True,
        "selected_model": resolved,
        "label": format_model_label(resolved),
    }


@router.get("/api/copilot/skills")
def list_skills() -> dict[str, Any]:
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
            except Exception as _exc:
                logging.getLogger(__name__).debug("%s", _exc)
            tools_dict[t_name] = {"doc": doc, "parameters": params}
        out[name] = {
            "name": name,
            "summary": info["summary"],
            "description": info.get("description") or info["summary"],
            "why": info.get("why") or "",
            "tools": tools_dict,
        }
    return {"ok": True, "skills": out}


@router.get("/api/copilot/skills/{skill_name}")
def get_skill_detail(skill_name: str) -> dict[str, Any]:
    """Return full detail, SKILL.md markdown, and tool schemas for a single registered skill."""
    skills = discover_skills()
    info = skills.get(skill_name)
    if not info:
        raise HTTPException(status_code=404, detail=f"Skill '{skill_name}' not found")
    tools_dict = {}
    for t_name, fn in info["tools"].items():
        full_doc = (fn.__doc__ or "").strip()
        doc = full_doc.splitlines()[0] if full_doc else ""
        params = []
        try:
            sig = inspect.signature(fn)
            for p_name, param in sig.parameters.items():
                if p_name in ("db_path",):
                    continue
                def_val = param.default if param.default != inspect.Parameter.empty else ""
                ann = str(param.annotation) if param.annotation != inspect.Parameter.empty else ""
                params.append({
                    "name": p_name,
                    "default": str(def_val) if def_val is not None else "",
                    "required": param.default == inspect.Parameter.empty,
                    "type": ann,
                })
        except Exception as _exc:
            logging.getLogger(__name__).debug("%s", _exc)
        tools_dict[t_name] = {"doc": doc, "full_doc": full_doc, "parameters": params}
    doc_path = Path(info.get("doc_path") or "")
    doc_markdown = ""
    if doc_path.exists():
        doc_markdown = doc_path.read_text(encoding="utf-8", errors="ignore")
    return {
        "ok": True,
        "skill": {
            "name": skill_name,
            "summary": info["summary"],
            "description": info.get("description") or info["summary"],
            "why": info.get("why") or "",
            "doc_path": str(doc_path),
            "doc_markdown": doc_markdown,
            "tools": tools_dict,
        },
    }


@router.post("/api/copilot/run/{skill_name}/{tool_name}")
def run_skill_tool(skill_name: str, tool_name: str, req: ToolRunReq) -> dict[str, Any]:
    from nexus.server import tool_guard

    verdict = tool_guard.evaluate(f"{skill_name}.{tool_name}", req.args)
    if verdict["status"] != "allow":
        raise HTTPException(status_code=403, detail=verdict)
    try:
        return run_tool(skill_name, tool_name, **req.args)
    except Exception as exc:
        log_error(f"{skill_name}.{tool_name}", str(exc), req.args)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/api/copilot/chat")
def copilot_chat(req: ChatReq) -> dict[str, Any]:
    from nexus.server import llm_pool, llm_recorder

    t0 = time.perf_counter()
    prompt_to_send = req.prompt
    kreol_hit = None
    auto_skill = auto_route_skill(req.prompt)
    if is_kreol_text(req.prompt):
        g = ground_kreol_context(req.prompt, limit=8)
        kreol_hit = g
        if g.get("glossary_block"):
            prompt_to_send = (
                f"{req.prompt}\n\n"
                f"[Mauritian Kreol Dictionary Reference (reply naturally in authentic Kreol Morisien if user wrote in Kreol):\n"
                f"{g['glossary_block']}]"
            )
    if auto_skill and auto_skill.get("result") is not None:
        prompt_to_send = (
            f"{prompt_to_send}\n\n"
            f"[Auto-Executed Skill `{auto_skill['skill']}.{auto_skill['tool']}` Live Output — cite exact verified numbers/facts:\n"
            f"{json.dumps(auto_skill['result'], default=str)[:2200]}]"
        )
    try:
        sovereign_only = is_sovereign_local_only()
        if req.provider == "gemini" and not sovereign_only:
            res = chat_gemini(prompt_to_send, model=req.model)
        elif req.provider == "ollama" or sovereign_only:
            res = chat_ollama(prompt_to_send, model=req.model, mode=req.mode)
        else:
            try:
                res = chat_ollama(prompt_to_send, model=req.model, mode=req.mode)
                if not res.get("ok"):
                    raise RuntimeError(res.get("error", "Local Ollama unavailable"))
            except Exception:
                def _invoke(prof: LLMProfile) -> dict[str, Any]:
                    r = chat_gemini(prompt_to_send, model=req.model or prof.model) if prof.provider == "gemini" else chat_ollama(prompt_to_send, model=req.model or prof.model)
                    if not r.get("ok"):
                        raise RuntimeError(r.get("error", "Provider failed"))
                    return r
                _, res = llm_pool.execute(_invoke)
    except Exception as exc:
        log_error("copilot_chat", str(exc), {"prompt": req.prompt[:160]})
        if auto_skill and auto_skill.get("result") is not None:
            res = {
                "ok": True,
                "provider": "auto_skill_deterministic",
                "model": f"{auto_skill['skill']}.{auto_skill['tool']}",
                "text": f"[{auto_skill['skill']}.{auto_skill['tool']}]\n" + json.dumps(auto_skill["result"], indent=2, default=str)[:2200],
            }
        else:
            fallback_lines = []
            if kreol_hit and kreol_hit.get("glossary_block"):
                fallback_lines.append("Bonzour Boss! (Offline Kreol Dictionary Match):\n" + kreol_hit["glossary_block"])
            else:
                fallback_lines.append("aiDeven local engines are ready (all skills work deterministically without cloud). Local/cloud LLM returned an error:")
            fallback_lines.append(f"\nDiagnostic: {str(exc)[:300]}")
            res = {"ok": False, "provider": "offline_fallback", "model": "deterministic", "text": "\n".join(fallback_lines), "error": str(exc)[:300]}

    if auto_skill:
        res["auto_skill"] = auto_skill
    ms = (time.perf_counter() - t0) * 1000.0
    if "deven_alignment" not in res and res.get("text"):
        res["deven_alignment"] = audit_deven_alignment(res["text"])
    llm_recorder.record(res.get("provider", req.provider), res.get("model", ""), req.prompt, res.get("text", ""), ms)
    return res


@router.get("/api/rag/search")
def api_rag_search(q: str = "security audit") -> dict[str, Any]:
    """Execute local keyword/RAG search across docs/*.md and mau.db records."""
    query = (q or "").strip().lower()
    results: list[dict[str, Any]] = []
    if query:
        for md in sorted((ROOT_DIR / "docs").glob("*.md")):
            txt = md.read_text(encoding="utf-8", errors="ignore")
            if query in txt.lower():
                idx = txt.lower().find(query)
                snippet = txt[max(0, idx - 80): idx + 160].replace("\n", " ").strip()
                results.append({"source": f"docs/{md.name}", "title": md.stem, "snippet": snippet})
        for r in ops_repo.search_products_catalog(query):
            results.append({"source": f"products_catalog:{r['id']}", "title": f"{r['name']} ({r['client']})", "snippet": (r["pitch_en"] or "")[:200]})
    return {"ok": True, "query": q, "count": len(results), "results": results}


@router.get("/api/kreol/lookup")
def api_kreol_lookup(q: str = "", limit: int = 10) -> dict[str, Any]:
    """Bidirectional Mauritian Kreol <-> English dictionary lookup (2,166 assimilated entries)."""
    if not q.strip():
        return kreol_stats()
    return lookup_kreol(q, limit=limit)


def _load_morning_local_counts() -> tuple[int, int, int]:
    """Load real local entity, leads pipeline, and contact history counts."""
    mau_companies = 0
    try:
        mau_companies = ops_repo.count_entities()
    except Exception as _exc:
        logging.getLogger(__name__).debug("%s", _exc)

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
            except Exception as _exc:
                logging.getLogger(__name__).debug("%s", _exc)
    return mau_companies, leads_count, contacts_count


def _build_morning_top_moves(remaining_client_slots: int) -> list[dict[str, Any]]:
    """Build the Stage 1 top executive moves list."""
    return [
        {
            "id": "m1",
            "title": f"Fill 1 of {remaining_client_slots} open client slot(s) with a 48h IT Architecture Audit",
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
            "title": "Run Email Deliverability & Dead-Bounce Health Audit",
            "subtitle": "Verify MX records and keep Gmail/SMTP sender reputation clean",
            "action_skill": "email_deliverability_shield",
            "action_tool": "email_health_report",
            "action_args": {},
            "stage": 4,
        },
    ]


def _summarize_morning_interactions() -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Return active conversation threads and status counts."""
    from nexus.server import conversations_store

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
    return active_interactions, inter_counts


def _load_morning_telemetry_snapshot() -> tuple[Any, Any, Any, Any]:
    """Load daily joke, Mauritius weather/calendar status, and infrastructure health snapshot."""
    from copilot.infrastructure_telemetry import check_project_infrastructure
    from copilot.morning_brief_service import (
        get_daily_joke,
        get_mauritius_calendar_status,
        get_mauritius_weather_alerts,
    )

    return (
        get_daily_joke(),
        get_mauritius_weather_alerts(),
        get_mauritius_calendar_status(),
        check_project_infrastructure(),
    )


@router.get("/api/brief/morning")
def morning_brief() -> dict[str, Any]:
    """Live Stage 1 Morning Executive Brief — strictly real data, zero mocks."""
    from nexus.server import tool_guard

    cap = run_tool("bandwidth_guardian", "check_commitments")["result"]
    block = run_tool("bandwidth_guardian", "check_time_block")["result"]

    commitments_path = ROOT_DIR / "copilot" / "commitments.json"
    cfg = json.loads(commitments_path.read_text(encoding="utf-8")) if commitments_path.exists() else {}

    mau_companies, leads_count, contacts_count = _load_morning_local_counts()
    pending = list(tool_guard.pending.values())
    moves = _build_morning_top_moves(cap["remaining_client_slots"])

    hour = datetime.now().hour
    greeting = "Good morning, Deven" if hour < 12 else ("Good afternoon, Deven" if hour < 18 else "Good evening, Deven")

    active_interactions, inter_counts = _summarize_morning_interactions()
    joke, alerts, cal, infra = _load_morning_telemetry_snapshot()

    return {
        "ok": True,
        "greeting": greeting,
        "daily_joke": joke,
        "mauritius_alerts": alerts,
        "mauritius_calendar": cal,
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


@router.get("/api/news/mauritius")
def mauritius_morning_paper(refresh: bool = False) -> dict[str, Any]:
    """Fetch today's live Mauritius headlines from Le Mauricien, L'Express, and Défi Média (locked 15-min cache, canonical URLs)."""
    now = time.time()
    if not refresh and _NEWS_CACHE["data"] and (now - _NEWS_CACHE["ts"]) < 900:
        return _NEWS_CACHE["data"]

    with _NEWS_LOCK:
        now = time.time()
        if not refresh and _NEWS_CACHE["data"] and (now - _NEWS_CACHE["ts"]) < 900:
            return _NEWS_CACHE["data"]

        sources = [
            ("Le Mauricien", ["https://www.lemauricien.com/feed/"]),
            ("L'Express", ["https://news.google.com/rss/search?q=site:lexpress.mu&hl=fr&gl=FR&ceid=FR:fr"]),
            ("Défi Média", ["https://defimedia.info/rss.xml"]),
            ("ION News", ["https://news.google.com/rss/search?q=site:ionnews.mu&hl=fr&gl=FR&ceid=FR:fr"]),
        ]

        results: list[dict[str, Any]] = []
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) aiDeven-MorningPaper/1.0"}

        with httpx.Client(timeout=6.0, follow_redirects=True, headers=headers) as client:
            for name, urls in sources:
                items: list[dict[str, str]] = []
                used_url = ""
                for u in urls:
                    try:
                        r = client.get(u)
                        if r.status_code != 200 or not r.text:
                            continue
                        body = r.text
                        if "<item" in body or "<entry" in body:
                            try:
                                root = ET.fromstring(body.encode("utf-8", errors="ignore"))
                                for el in root.findall(".//item")[:14]:
                                    t = html_mod.unescape((el.findtext("title") or "").strip())
                                    link = (el.findtext("link") or u).strip()
                                    pub = (el.findtext("pubDate") or el.findtext("published") or "").strip()
                                    if t and len(t) > 12 and not t.lower().startswith("lexpress.mu | toute l'actualité"):
                                        items.append({"title": t, "url": link, "published": pub[:22] if pub else "Today"})
                            except Exception as _exc:
                                logging.getLogger(__name__).debug("%s", _exc)
                        if items:
                            used_url = u
                            break
                    except Exception:
                        continue
                results.append({"source": name, "url": used_url or urls[-1], "count": len(items[:12]), "headlines": items[:12]})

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
