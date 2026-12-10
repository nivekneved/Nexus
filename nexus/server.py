#!/usr/bin/env python3
"""
aiDeven — Unified Sovereign Executive Co-Pilot & Platform Server
----------------------------------------------------------------
Mounts:
  - /                       Executive Command Center UI (zero mock numbers)
  - /api/health             Live system health across all subsystems
  - /api/copilot/*          8-Skill Executive Co-Pilot (Gemini Pro + Ollama)
  - /api/guard/*            Artex-Guard Python defensive core (HITL, LLMPool, Notify)
  - /api/memory/*           Ruflo Memory MCP client (with SQLite fallback)
  - /api/local-ai/*         Mau-AI (36,524 Mauritian companies, FTS5, Ollama, Voice)
  - /api/platform/agents    16 verified working Nexus agents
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

from copilot.runtime import chat_gemini, chat_ollama, discover_skills, run_tool
from nexus.core.artex_guard import LLMProfile, LLMPool, LLMRecorder, MaskedNotifier, ToolGuard
from services.memory_mcp.client import MemoryClient

app = FastAPI(title="aiDeven — Unified Sovereign AI Executive Platform", version="1.0.0")

# Initialize Artex-Guard Python defensive subsystems
tool_guard = ToolGuard(audit_log_path=ROOT_DIR / "data" / "tool_guard_audit.jsonl")
llm_recorder = LLMRecorder(log_path=ROOT_DIR / "data" / "llm_calls.jsonl")
notifier = MaskedNotifier()
llm_pool = LLMPool(
    profiles=[
        LLMProfile(name="gemini-pro", provider="gemini", model=os.getenv("GEMINI_MODEL", "gemini-2.5-pro"), api_key_env="GEMINI_API_KEY"),
        LLMProfile(name="ollama-local", provider="ollama", model=os.getenv("OLLAMA_TOOL_MODEL", "qwen2.5:1.5b"), base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")),
    ],
    rotate=False,
)
memory_client = MemoryClient()

# Mount Mau-AI local sovereign engine if available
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


@app.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    idx = PLATFORM_DIR / "static" / "index.html"
    return idx.read_text(encoding="utf-8")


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
    }


@app.get("/api/copilot/skills")
def list_skills() -> dict[str, Any]:
    skills = discover_skills()
    return {
        "ok": True,
        "skills": {
            name: {
                "summary": info["summary"],
                "tools": {t: ((fn.__doc__ or "").strip().splitlines()[0] if fn.__doc__ else "") for t, fn in info["tools"].items()},
            }
            for name, info in skills.items()
        },
    }


@app.post("/api/copilot/run/{skill_name}/{tool_name}")
def run_skill_tool(skill_name: str, tool_name: str, req: ToolRunReq) -> dict[str, Any]:
    verdict = tool_guard.evaluate(f"{skill_name}.{tool_name}", req.args)
    if verdict["status"] != "allow":
        raise HTTPException(status_code=403, detail=verdict)
    try:
        return run_tool(skill_name, tool_name, **req.args)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/copilot/chat")
def copilot_chat(req: ChatReq) -> dict[str, Any]:
    t0 = time.perf_counter()
    if req.provider == "gemini":
        res = chat_gemini(req.prompt, model=req.model)
    elif req.provider == "ollama":
        res = chat_ollama(req.prompt, model=req.model)
    else:
        def _invoke(prof: LLMProfile) -> dict[str, Any]:
            r = chat_gemini(req.prompt, model=req.model or prof.model) if prof.provider == "gemini" else chat_ollama(req.prompt, model=req.model or prof.model)
            if not r.get("ok"):
                raise RuntimeError(r.get("error", "Provider failed"))
            return r
        _, res = llm_pool.execute(_invoke)

    ms = (time.perf_counter() - t0) * 1000.0
    llm_recorder.record(res.get("provider", req.provider), res.get("model", ""), req.prompt, res.get("text", ""), ms)
    return res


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
