#!/usr/bin/env python3
"""
aiDeven — Local-First Business Operations OS & Multi-Provider AI Orchestrator
-----------------------------------------------------------------------------
Created in Mauritius by Karuna Deven Pawaray (English · Français · Kreol Morisien).
Mounts:
  - /                       Workspace Command Center UI (backed by SQLite mau.db)
  - /api/health             Live system health across all subsystems
  - /api/copilot/*          Executive Co-Pilot (trilingual EN / FR / Kreol)
  - /api/system/settings    Masked .env & white-label tenant config UI
  - /api/system/preflight   First-run software & environment readiness checks
  - /api/guard/*            aiDeven Guard defensive core (HITL, Pool, Notify)
  - /api/memory/*           Local SQLite memory
  - /local-ai/*             Local directory / FTS5 / Kreol voice app
  - /api/platform/agents    Autonomous operations agents
"""

from __future__ import annotations

import os
import re
import secrets as _secrets
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse as _urlparse

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(*_args: Any, **_kwargs: Any) -> bool:
        return False

from fastapi import FastAPI, Request as _Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse, JSONResponse as _JSONResponse, Response
from fastapi.staticfiles import StaticFiles

ROOT_DIR = Path(__file__).resolve().parent.parent
PLATFORM_DIR = Path(__file__).resolve().parent
for p in (str(ROOT_DIR), str(PLATFORM_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

load_dotenv(ROOT_DIR / ".env")

from copilot.conversations_store import ConversationsStore
from copilot.outreach_autopilot import OutreachAutopilot
from copilot.runtime import discover_skills
from copilot.synergy_engine import log_error, self_heal_and_improve
from nexus.core.addon_loader import (
    mount_addons,
    render_enabled_addon_html,
    render_enabled_addon_scripts,
    run_addon_schemas,
)
from nexus.core.artex_guard import LLMProfile, LLMPool, LLMRecorder, MaskedNotifier, ToolGuard
from services.memory_mcp.client import MemoryClient

app = FastAPI(title="aiDeven — Unified Sovereign AI Executive Platform", version="1.0.0")

# ---------------------------------------------------------------------------
# Localhost Shield: blocks malicious websites from controlling aiDeven through
# your browser (DNS-rebinding + cross-site request forgery protection).
# Only requests addressed to this machine, from aiDeven's own pages, are accepted.
# ---------------------------------------------------------------------------
_IS_PROD = os.getenv("AIDEVEN_ENV", "").strip().lower() == "production"
_COOKIE_SECURE = os.getenv("AIDEVEN_COOKIE_SECURE", "").strip().lower() in ("1", "true", "yes") or (
    os.getenv("AIDEVEN_COOKIE_SECURE") is None and _IS_PROD
)
_ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1"} | (
    set() if _IS_PROD else {"testserver"}
) | {
    h.strip().lower() for h in os.getenv("AIDEVEN_ALLOWED_HOSTS", "").split(",") if h.strip()
}

_PRIVATE_OUTPUT_PREFIXES = (
    "/output/invoices/",
    "/output/case_files/",
    "/output/job_applications/",
    "/output/reports/",
)

_TOKEN_FILE = ROOT_DIR / "data" / ".local_token"


def _load_or_create_local_token() -> str:
    env_tok = os.getenv("AIDEVEN_LOCAL_TOKEN", "").strip()
    if env_tok:
        return env_tok
    try:
        if _TOKEN_FILE.exists():
            tok = _TOKEN_FILE.read_text(encoding="utf-8").strip()
            if len(tok) >= 24:
                return tok
        _TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
        tok = _secrets.token_urlsafe(32)
        _TOKEN_FILE.write_text(tok, encoding="utf-8")
        return tok
    except OSError:
        return _secrets.token_urlsafe(32)


_LOCAL_SESSION_TOKEN = _load_or_create_local_token()
_SESSION_COOKIE_NAME = "aideven_session"
_AUTH_EXEMPT_PREFIXES = ("/api/webhooks/", "/api/health")


@app.middleware("http")
async def _localhost_shield(request: _Request, call_next):
    host = (request.headers.get("host") or "").rsplit(":", 1)[0].strip("[]").lower()
    if host not in _ALLOWED_HOSTS:
        return _JSONResponse({"ok": False, "error": "Forbidden host"}, status_code=403)

    path_raw = request.url.path or ""
    path_lower = path_raw.lower()
    if ".." in path_raw or "%2e%2e" in path_lower or "\\" in path_raw:
        return _JSONResponse({"ok": False, "error": "Invalid path"}, status_code=400)
    if any(path_lower.startswith(p) for p in _PRIVATE_OUTPUT_PREFIXES):
        return _JSONResponse({"ok": False, "error": "Private output directory blocked"}, status_code=403)

    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        origin = request.headers.get("origin") or request.headers.get("referer") or ""
        if origin:
            o_host = (_urlparse(origin).hostname or "").lower()
            if o_host not in _ALLOWED_HOSTS:
                return _JSONResponse({"ok": False, "error": "Cross-site request blocked"}, status_code=403)
    if (
        (_IS_PROD or host != "testserver")
        and path_lower.startswith("/api/")
        and not any(path_lower.startswith(p) for p in _AUTH_EXEMPT_PREFIXES)
    ):
        cookie_tok = request.cookies.get(_SESSION_COOKIE_NAME, "")
        header_tok = request.headers.get("x-aideven-token", "")
        supplied = header_tok or cookie_tok
        if not supplied or not _secrets.compare_digest(supplied, _LOCAL_SESSION_TOKEN):
            return _JSONResponse(
                {"ok": False, "error": "Unauthorized: open http://127.0.0.1:8000/ first or pass X-AiDeven-Token"},
                status_code=401,
            )
    response = await call_next(request)
    if request.url.path.startswith("/output/products/"):
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    else:
        response.headers.setdefault("X-Frame-Options", "DENY")
    if path_lower == "/" or path_lower.endswith(".html"):
        response.headers.setdefault("Cache-Control", "no-cache, no-store, must-revalidate")
    elif path_lower.startswith("/static/fonts/"):
        response.headers.setdefault("Cache-Control", "public, max-age=31536000, immutable")
    elif path_lower.startswith("/static/") and "v" in request.query_params:
        response.headers.setdefault("Cache-Control", "public, max-age=86400")
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(self), geolocation=()")
    response.headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
    return response


app.add_middleware(GZipMiddleware, minimum_size=1024)


def _init_mau_db_wal() -> None:
    from nexus.core.db_path import get_mau_db_path
    from nexus.data.db import ensure_mau_wal_and_indexes
    from nexus.data.migrations import run_db_migrations

    db_path = get_mau_db_path()
    ensure_mau_wal_and_indexes(db_path)
    try:
        run_db_migrations(db_path=db_path, create_backup=False)
    except Exception as exc:
        log_error("startup.migrations", str(exc))


_init_mau_db_wal()

# Initialize aiDeven Guard Python defensive subsystems
tool_guard = ToolGuard(audit_log_path=ROOT_DIR / "data" / "tool_guard_audit.jsonl")
llm_recorder = LLMRecorder(log_path=ROOT_DIR / "data" / "llm_calls.jsonl")
notifier = MaskedNotifier()
llm_pool = LLMPool(
    profiles=[
        LLMProfile(name="local-tool", provider="ollama", model=os.getenv("OLLAMA_TOOL_MODEL", "qwen2.5:1.5b"), base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")),
        LLMProfile(name="local-fast", provider="ollama", model=os.getenv("OLLAMA_FAST_MODEL", "qwen2.5:0.5b"), base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")),
        LLMProfile(name="primary-fast", provider="gemini", model=os.getenv("GEMINI_FAST_MODEL", "gemini-2.5-flash"), api_key_env="GEMINI_API_KEY"),
        LLMProfile(name="primary-pro", provider="gemini", model=os.getenv("GEMINI_MODEL", "gemini-2.5-pro"), api_key_env="GEMINI_API_KEY"),
        LLMProfile(name="openai-mini", provider="openai", model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"), api_key_env="OPENAI_API_KEY"),
        LLMProfile(name="deepseek-chat", provider="deepseek", model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"), api_key_env="DEEPSEEK_API_KEY"),
        LLMProfile(name="ollama-cloud", provider="ollama_cloud", model=os.getenv("OLLAMA_CLOUD_MODEL", "qwen2.5:7b"), api_key_env="OLLAMA_API_KEY"),
    ],
    rotate=False,
)
memory_client = MemoryClient()
conversations_store = ConversationsStore()
outreach_autopilot = OutreachAutopilot(conversations_store)


def _background_autosync_worker() -> None:
    """Universal 24/7 Background Auto-Sync Worker for emails, state, and self-healing."""
    while True:
        time.sleep(600)
        try:
            conversations_store.sync_imap_replies()
        except Exception as exc:
            log_error("background_autosync.imap", str(exc))
        try:
            self_heal_and_improve()
        except Exception as exc:
            log_error("background_autosync.self_heal", str(exc))


# Static & local-ai mounts
static_dir = ROOT_DIR / "nexus" / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
output_dir = ROOT_DIR / "output"
if output_dir.exists():
    app.mount("/output", StaticFiles(directory=str(output_dir)), name="output")

try:
    from local_ai.app import app as mau_ai_app
    app.mount("/local-ai", mau_ai_app)
    MAU_MOUNTED = True
except Exception as exc:
    log_error("startup.mount_local_ai", str(exc))
    MAU_MOUNTED = False


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="16" fill="#080b12"/><circle cx="32" cy="32" r="14" fill="#d4af37"/></svg>'
    return Response(content=svg, media_type="image/svg+xml")


@app.get("/", response_class=HTMLResponse)
def dashboard() -> HTMLResponse:
    idx = PLATFORM_DIR / "static" / "index.html"
    raw = idx.read_text(encoding="utf-8")
    html_out = re.sub(
        r"<!-- INCLUDE:([a-zA-Z0-9_./-]+) -->",
        lambda m: (PLATFORM_DIR / "static" / m.group(1)).read_text(encoding="utf-8")
        if (PLATFORM_DIR / "static" / m.group(1)).is_file()
        else m.group(0),
        raw,
    )
    html_out = html_out.replace("<!-- ADDONS:UI_HTML -->", render_enabled_addon_html())
    html_out = html_out.replace("<!-- ADDONS:UI_JS -->", render_enabled_addon_scripts())
    resp = HTMLResponse(content=html_out)
    resp.set_cookie(
        key=_SESSION_COOKIE_NAME,
        value=_LOCAL_SESSION_TOKEN,
        httponly=True,
        samesite="strict",
        secure=_COOKIE_SECURE,
        path="/",
    )
    return resp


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


# Register modular API routers
from nexus.api.addons import router as addons_router
from nexus.api.chief_ops_routes import router as chief_ops_router
from nexus.api.copilot_brief_routes import router as copilot_brief_router
from nexus.api.crm_products_routes import router as crm_products_router
from nexus.api.dealroom import router as dealroom_router
from nexus.api.downloads import router as downloads_router
from nexus.api.fin_docs_routes import router as fin_docs_router
from nexus.api.mind_ops_routes import router as mind_ops_router
from nexus.api.safe_contacts_routes import router as safe_contacts_router
from nexus.api.settings_routes import router as settings_router
from nexus.api.sites import router as sites_router
from nexus.api.system_providers import router as system_providers_router
from nexus.api.tenant import router as tenant_router
from nexus.api.webhooks import router as webhooks_router

for _r in (
    dealroom_router,
    downloads_router,
    webhooks_router,
    addons_router,
    tenant_router,
    settings_router,
    sites_router,
    system_providers_router,
    crm_products_router,
    safe_contacts_router,
    fin_docs_router,
    copilot_brief_router,
    mind_ops_router,
    chief_ops_router,
):
    app.include_router(_r)

run_addon_schemas()
mount_addons(app)
