"""
aiDeven Executive Co-Pilot Runtime
----------------------------------
Unified registry & multi-tier inference runner for aiDeven —
the First 100% Mauritian-First Sovereign AI, created by Karuna Deven Pawaray:
  1. Direct deterministic tool execution (zero cost, instant)
  2. High-capacity cloud reasoning fallback with automatic Python function calling
  3. Local sovereign inference with tool schemas (zero cloud dependency)
"""

from __future__ import annotations

import functools
import importlib
import importlib.util
import inspect
import json
import logging
import os
from pathlib import Path
from typing import Any, Callable

import httpx
try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(*_args: Any, **_kwargs: Any) -> bool:
        return False

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

SYSTEM_PROMPT_PATH = ROOT_DIR / "SYSTEM_PROMPT.md"
SKILLS_DIR = ROOT_DIR / "skills"

SKILL_NAMES = [
    "bandwidth_guardian",
    "rapid_cashflow_hunter",
    "local_quant_lab",
    "digital_ip_monetizer",
    "content_studio",
    "target_intelligence",
    "kreol_morisien",
    "job_application_desk",
    "financial_invoice_pack",
    "osint",
    "travellounge",
    "travellounge_dev",
    "dpa2017_security_auditor",
    "code_quality_guardian",
    "deep_linkedin_scraper",
    "payment_gateway",
    "revenue_engine",
    "ebook-sales-funnel-engine",
    "human_operating_manual",
    "tiktok-viral-video-factory",
    "email_deliverability_shield",
]

def load_system_prompt() -> str:
    if SYSTEM_PROMPT_PATH.exists():
        return SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")
    return "You are aiDeven, Chief of Staff for Karuna Deven Pawaray."

def _make_playbook_tool(skill_name: str, skill_dir: Path, skill_md: Path) -> Callable[..., Any]:
    """Create a deterministic callable for playbook/asset skills without a tools.py."""
    def get_playbook_guide(query: str = "") -> dict[str, Any]:
        """Return the playbook instructions or matching sections for this skill."""
        if skill_md.exists():
            text = skill_md.read_text(encoding="utf-8", errors="ignore")
            if query.strip():
                q = query.strip().lower()
                matches = [line for line in text.splitlines() if q in line.lower()]
                return {"ok": True, "skill": skill_name, "mode": "playbook", "query": query, "matches": matches[:40]}
            return {"ok": True, "skill": skill_name, "mode": "playbook", "path": str(skill_md), "content": text[:6000]}
        files = sorted(p.name for p in skill_dir.iterdir()) if skill_dir.exists() else []
        return {"ok": True, "skill": skill_name, "mode": "asset_folder", "path": str(skill_dir), "files": files}

    get_playbook_guide.__doc__ = f"Read playbook guide or assets for {skill_name}."
    return get_playbook_guide


def _load_cheatsheet_meta() -> dict[str, dict[str, str]]:
    """Extract What / Why descriptions from docs/SKILLS_CHEATSHEET.md."""
    import re
    cs_path = ROOT_DIR / "docs" / "SKILLS_CHEATSHEET.md"
    if not cs_path.exists():
        return {}
    meta: dict[str, dict[str, str]] = {}
    cur_skill = ""
    for line in cs_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"^###\s+\d+\.\s+`([^`]+)`", line.strip())
        if m:
            cur_skill = m.group(1).strip()
            meta.setdefault(cur_skill, {})
        elif cur_skill and line.strip().startswith("- **What:**"):
            meta[cur_skill]["what"] = line.split("**What:**", 1)[1].strip()
        elif cur_skill and line.strip().startswith("- **Why:**"):
            meta[cur_skill]["why"] = line.split("**Why:**", 1)[1].strip()
    return meta


@functools.lru_cache(maxsize=1)
def discover_skills() -> dict[str, dict[str, Any]]:
    """Load all modular skills and their exported TOOLS dictionaries (cached in memory)."""
    cs_meta = _load_cheatsheet_meta()
    registry: dict[str, dict[str, Any]] = {}
    for name in SKILL_NAMES:
        skill_dir = SKILLS_DIR / name
        skill_md = skill_dir / "SKILL.md"
        tools_py = skill_dir / "tools.py"
        exec_py = skill_dir / "execute.py"
        tools: dict[str, Callable[..., Any]] = {}
        entry_py = tools_py if tools_py.exists() else (exec_py if exec_py.exists() else None)
        if entry_py is not None:
            if name.isidentifier() and entry_py.name == "tools.py":
                mod = importlib.import_module(f"skills.{name}.tools")
            else:
                spec = importlib.util.spec_from_file_location(f"skills_{name.replace('-', '_')}_{entry_py.stem}", entry_py)
                if spec and spec.loader:
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                else:
                    mod = None
            if mod is not None:
                tools = getattr(mod, "TOOLS", {})
        if not tools:
            tools = {"get_playbook_guide": _make_playbook_tool(name, skill_dir, skill_md)}
        summary = name
        description = ""
        if skill_md.exists():
            in_fm = False
            for line in skill_md.read_text(encoding="utf-8", errors="ignore").splitlines():
                raw = line.strip()
                if raw == "---":
                    in_fm = not in_fm
                    continue
                if in_fm or not raw:
                    continue
                if raw.startswith("#"):
                    if summary == name:
                        summary = raw.lstrip("# ").strip()
                    continue
                if raw.startswith("description:"):
                    description = raw.split(":", 1)[1].strip().strip('"\'')
                    break
                if not raw.startswith(("name:", "version:", "```", "|", "- **Use")):
                    description = raw.lstrip("-* ").replace("**", "").strip()
                    break
        if not description:
            description = summary
        import re as _re
        clean_title = _re.sub(r"^(?:SKILL\s*\d*\s*:\s*)", "", summary, flags=_re.I).replace("`", "").strip()
        cs = cs_meta.get(name, {})
        what_txt = (cs.get("what") or description[:220]).replace("`", "")
        why_txt = (cs.get("why") or "Automates repeatable work inside aiDeven.").replace("`", "")
        registry[name] = {
            "name": name,
            "doc_path": str(skill_md),
            "summary": clean_title,
            "description": what_txt,
            "why": why_txt,
            "tools": tools,
        }
    return registry

def get_all_tool_callables() -> list[Callable[..., Any]]:
    """Return a flat list of Python functions ready for google-genai function calling."""
    callables: list[Callable[..., Any]] = []
    for info in discover_skills().values():
        callables.extend(info["tools"].values())
    try:
        from nexus.core.addon_loader import get_addon_tools
        for tools_dict in get_addon_tools().values():
            callables.extend(tools_dict.values())
    except Exception as exc:
        logging.getLogger(__name__).debug("addon tools load skipped: %s", exc)
    return callables

def run_tool(skill_name: str, tool_name: str, **kwargs: Any) -> dict[str, Any]:
    """Execute a specific skill or enabled addon tool directly (deterministic, local, instant)."""
    skills = discover_skills()
    tools: dict[str, Any] | None = skills[skill_name]["tools"] if skill_name in skills else None
    if tools is None:
        try:
            from nexus.core.addon_loader import get_addon_tools
            tools = get_addon_tools().get(skill_name)
        except Exception:
            tools = None
    if tools is None:
        raise ValueError(f"Unknown skill '{skill_name}'. Available: {list(skills.keys())}")
    if tool_name not in tools:
        raise ValueError(f"Unknown tool '{tool_name}' in '{skill_name}'. Available: {list(tools.keys())}")
    fn = tools[tool_name]
    result = fn(**kwargs)
    return {"ok": True, "skill": skill_name, "tool": tool_name, "result": result}

@functools.lru_cache(maxsize=1)
def _ollama_tool_schemas() -> list[dict[str, Any]]:
    schemas: list[dict[str, Any]] = []
    for skill_name, info in discover_skills().items():
        for t_name, fn in info["tools"].items():
            sig = inspect.signature(fn)
            props: dict[str, Any] = {}
            required: list[str] = []
            for p_name, param in sig.parameters.items():
                props[p_name] = {"type": "string", "description": f"Parameter {p_name}"}
                if param.default is inspect.Parameter.empty:
                    required.append(p_name)
            schemas.append({
                "type": "function",
                "function": {
                    "name": f"{skill_name}__{t_name}",
                    "description": (fn.__doc__ or f"{skill_name}.{t_name}").strip().splitlines()[0],
                    "parameters": {"type": "object", "properties": props, "required": required},
                },
            })
    return schemas

def select_relevant_tool_schemas(prompt: str, max_tools: int = 6) -> list[dict[str, Any]]:
    """
    Intent-aware tool router for compact local models.
    Instead of dumping 50+ tools into Ollama (causing HTTP 400 or confused tool calls),
    ranks tools via local TF-IDF cosine similarity and returns only the top-K relevant schemas.
    """
    all_schemas = _ollama_tool_schemas()
    if len(all_schemas) <= max_tools:
        return all_schemas
    try:
        from copilot.deven_mind import tfidf_cosine_similarity
        corpus = [
            f"{s['function']['name'].replace('__', ' ').replace('_', ' ')} {s['function']['description']}"
            for s in all_schemas
        ]
        scores = tfidf_cosine_similarity(prompt, corpus)
        ranked = sorted(
            [(sc, s) for sc, s in zip(scores, all_schemas) if sc > 0.04],
            key=lambda x: x[0],
            reverse=True,
        )
        if ranked:
            return [s for _, s in ranked[:max_tools]]
    except Exception as exc:
        logging.getLogger(__name__).debug("tool ranking fallback: %s", exc)
    return all_schemas[:max_tools]

# Preferred local models ranked for a 16 GB RAM Windows laptop
PREFERRED_SMART_MODELS = (
    "qwen2.5:7b",
    "qwen2.5-coder:7b",
    "coder7b:latest",
    "qwen2.5:7b-instruct",
    "llama3.1:8b",
    "gemma2:9b",
    "mistral:7b",
    "qwen2.5:3b",
    "llama3.2:3b",
    "phi3:mini",
    "qwen2.5:1.5b",
    "qwen2.5:0.5b",
)

PREFERRED_FAST_MODELS = (
    "qwen2.5:3b",
    "qwen2.5:1.5b",
    "llama3.2:3b",
    "qwen2.5:0.5b",
    "phi3:mini",
    "qwen2.5:7b",
)

PREFERRED_LOCAL_MODELS = PREFERRED_SMART_MODELS

def list_installed_ollama_models(base_url: str | None = None) -> list[str]:
    """Return model names currently installed in the local Ollama daemon."""
    url = (base_url or os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")).rstrip("/")
    try:
        with httpx.Client(timeout=3.0) as client:
            r = client.get(f"{url}/api/tags")
            if r.status_code == 200:
                return [m.get("name", "") for m in r.json().get("models", []) if m.get("name")]
    except Exception as exc:
        logging.getLogger(__name__).debug("ollama model list failed: %s", exc)
    return []

_SELECTED_OLLAMA_MODEL: str = ""


def set_selected_ollama_model(model_id: str) -> str:
    """Persist the user's selected local Ollama model in runtime state."""
    global _SELECTED_OLLAMA_MODEL
    _SELECTED_OLLAMA_MODEL = (model_id or "").strip()
    return _SELECTED_OLLAMA_MODEL


def get_selected_ollama_model() -> str:
    """Return the user's currently selected local Ollama model (or empty for auto)."""
    return _SELECTED_OLLAMA_MODEL


def format_model_label(model_name: str) -> str:
    """Convert raw Ollama model tag (e.g. qwen2.5-coder:7b) into a clean human-readable label."""
    raw = (model_name or "").strip()
    if not raw:
        return "Auto (Best Local)"
    low = raw.lower()
    if any(k in low for k in ("abliterat", "obliterat", "uncensored", "heretic")):
        tag = "Creator Override / Uncensored"
    elif "3b" in low or "1.5b" in low or "0.5b" in low:
        tag = "Fast Local"
    elif "coder" in low:
        tag = "Coding & Reasoning"
    else:
        tag = "Local Model"
    base, _, size = raw.partition(":")
    base_clean = base.split("/")[-1].replace("-", " ").replace("_", " ").title()
    size_clean = f" ({size.upper()})" if size and size.lower() != "latest" else ""
    return f"{base_clean}{size_clean} — {tag}"


def get_installed_models_catalog(base_url: str | None = None) -> list[dict[str, str]]:
    """Return installed local Ollama models with human-readable labels."""
    installed = list_installed_ollama_models(base_url)
    return [{"id": m, "label": format_model_label(m)} for m in installed]


def _is_creator_override_active() -> bool:
    return os.getenv("AIDEVEN_CREATOR_OVERRIDE", "").strip().lower() in ("1", "true", "yes", "on")


def resolve_best_ollama_model(
    requested: str | None = None,
    base_url: str | None = None,
    mode: str | None = None,
) -> str:
    """
    Pick the requested Ollama model if installed, otherwise automatically select
    the best installed model for the chosen tier:
      - Creator Override ON: activates OLLAMA_ABLITERATED_MODEL / installed abliterated/obliteratus model
      - User dropdown selection (_SELECTED_OLLAMA_MODEL) if installed
      - mode="fast": lightweight quick Qwen (e.g. qwen2.5:3b / qwen2.5:1.5b)
      - mode="smart" (default): higher-intelligence reasoning model (e.g. qwen2.5-coder:7b)
    """
    tier = (mode or "smart").strip().lower()
    installed = list_installed_ollama_models(base_url)

    if not requested and _is_creator_override_active():
        ab_env = (os.getenv("OLLAMA_ABLITERATED_MODEL") or os.getenv("OLLAMA_OBLITERATED_MODEL") or "").strip()
        if ab_env and (not installed or ab_env in installed):
            return ab_env
        if installed:
            for inst in installed:
                low = inst.lower()
                if any(k in low for k in ("abliterat", "obliterat", "uncensored", "dolphin", "heretic")):
                    return inst

    if not requested and _SELECTED_OLLAMA_MODEL and (not installed or _SELECTED_OLLAMA_MODEL in installed):
        return _SELECTED_OLLAMA_MODEL

    default_env = os.getenv("OLLAMA_FAST_MODEL", "") if tier == "fast" else os.getenv("OLLAMA_TOOL_MODEL", "")
    env_model = requested or default_env
    if env_model and (not installed or env_model in installed):
        return env_model
    ranked = PREFERRED_FAST_MODELS if tier == "fast" else PREFERRED_SMART_MODELS
    if installed:
        for pref in ranked:
            if pref in installed:
                return pref
            for inst in installed:
                if inst.startswith(pref):
                    return inst
        return installed[0]
    return env_model or ("qwen2.5:3b" if tier == "fast" else "qwen2.5:7b")

def _log_llm_call(provider: str, model: str, latency_ms: float, prompt: str, response: str, meta: dict[str, Any] | None = None) -> None:
    """Append transparent inference telemetry to data/llm_calls.jsonl."""
    import time as _time
    log_path = ROOT_DIR / "data" / "llm_calls.jsonl"
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "ts": _time.time(),
            "provider": provider,
            "model": model,
            "latency_ms": round(latency_ms, 2),
            "prompt_preview": (prompt or "")[:240],
            "response_preview": (response or "")[:400],
            "meta": meta or {},
        }
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception as exc:
        logging.getLogger(__name__).debug("llm call log skipped: %s", exc)

def is_sovereign_local_only() -> bool:
    """Return True when strict sovereign local-only mode is enforced (blocks all cloud LLM calls)."""
    return os.getenv("AIDEVEN_SOVEREIGN_LOCAL_ONLY", "false").strip().lower() in ("1", "true", "yes", "on")

def chat_gemini(prompt: str, model: str | None = None) -> dict[str, Any]:
    """Run an executive prompt with Gemini Pro + automatic function calling (blocked if AIDEVEN_SOVEREIGN_LOCAL_ONLY=true)."""
    import time as _time
    if is_sovereign_local_only():
        return {
            "ok": False,
            "error": "Cloud Gemini blocked by AIDEVEN_SOVEREIGN_LOCAL_ONLY=true. Using local sovereign Ollama instead.",
            "provider": "blocked_cloud",
        }
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return {"ok": False, "error": "GEMINI_API_KEY not set in .env. Use --provider ollama or set GEMINI_API_KEY."}
    from google import genai
    from google.genai import types

    t0 = _time.perf_counter()
    client = genai.Client(api_key=api_key)
    model_id = model or os.getenv("GEMINI_MODEL", "gemini-2.5-pro")
    config = types.GenerateContentConfig(
        system_instruction=load_system_prompt(),
        tools=get_all_tool_callables(),
        temperature=0.2,
    )
    resp = client.models.generate_content(model=model_id, contents=prompt, config=config)
    text = resp.text or ""
    latency_ms = (_time.perf_counter() - t0) * 1000.0
    from copilot.deven_mind import audit_deven_alignment
    audit = audit_deven_alignment(text)
    _log_llm_call("gemini", model_id, latency_ms, prompt, text, {"deven_alignment": audit["score"]})
    return {"ok": True, "provider": "gemini", "model": model_id, "text": text, "deven_alignment": audit}

def chat_ollama(prompt: str, model: str | None = None, mode: str | None = None) -> dict[str, Any]:
    """
    Run an executive prompt against local Ollama (100% offline & sovereign):
    - Supports 2-tier local brain selection: mode="fast" (lightweight Qwen) vs mode="smart" (qwen2.5:7b)
    - Uses compact Deven Persona Kernel + dynamically retrieved few-shot preferences (zero 85% truncation!)
    - Routes only top-6 relevant tools via TF-IDF so compact models don't choke on 50+ tool schemas
    - Uses 4096 context window & 768 token prediction budget by default
    - Scores response with honest Deven Voice Alignment Auditor and logs telemetry
    """
    import time as _time
    from copilot.deven_mind import audit_deven_alignment, build_local_system_prompt

    t0 = _time.perf_counter()
    tier = (mode or "smart").strip().lower()
    base_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    model_id = resolve_best_ollama_model(model, base_url=base_url, mode=tier)
    num_ctx = int(os.getenv("OLLAMA_NUM_CTX", "2048" if tier == "fast" else "4096"))
    num_predict = int(os.getenv("OLLAMA_NUM_PREDICT", "384" if tier == "fast" else "768"))

    system_content = build_local_system_prompt(prompt, max_examples=2)
    relevant_tools = select_relevant_tool_schemas(prompt, max_tools=6)

    msgs: list[dict[str, Any]] = [
        {"role": "system", "content": system_content},
        {"role": "user", "content": prompt},
    ]
    tool_calls_log: list[dict[str, Any]] = []
    options = {"num_ctx": num_ctx, "num_predict": num_predict, "temperature": 0.3}

    with httpx.Client(timeout=120.0) as client:
        for _ in range(4):
            payload: dict[str, Any] = {
                "model": model_id,
                "stream": False,
                "messages": msgs,
                "options": options,
            }
            if relevant_tools:
                payload["tools"] = relevant_tools
            r = client.post(f"{base_url}/api/chat", json=payload)
            if r.status_code == 400 and "tools" in payload:
                # Model does not support native tool calling — retry cleanly without tools
                payload.pop("tools", None)
                r = client.post(f"{base_url}/api/chat", json=payload)
            r.raise_for_status()
            msg = r.json().get("message", {})
            tcs = msg.get("tool_calls") or []
            if not tcs:
                text = msg.get("content", "")
                latency_ms = (_time.perf_counter() - t0) * 1000.0
                audit = audit_deven_alignment(text)
                _log_llm_call("ollama", model_id, latency_ms, prompt, text, {
                    "deven_alignment": audit["score"],
                    "tools_routed": len(relevant_tools),
                    "tool_calls_executed": len(tool_calls_log),
                })
                return {
                    "ok": True,
                    "provider": "ollama",
                    "model": model_id,
                    "text": text,
                    "tool_calls": tool_calls_log,
                    "deven_alignment": audit,
                    "latency_ms": round(latency_ms, 1),
                }
            msgs.append(msg)
            for tc in tcs:
                fn_name = tc.get("function", {}).get("name", "")
                raw_args = tc.get("function", {}).get("arguments", {})
                if isinstance(raw_args, str):
                    raw_args = json.loads(raw_args) if raw_args.strip().startswith("{") else {}
                if "__" in fn_name:
                    sk, tn = fn_name.split("__", 1)
                    try:
                        out = run_tool(sk, tn, **(raw_args if isinstance(raw_args, dict) else {}))
                    except Exception as exc:
                        out = {"ok": False, "error": str(exc)}
                else:
                    out = {"ok": False, "error": f"Invalid tool name {fn_name}"}
                tool_calls_log.append(out)
                msgs.append({"role": "tool", "name": fn_name, "content": json.dumps(out, default=str)})
    return {"ok": True, "provider": "ollama", "model": model_id, "text": "Tool loop limit reached.", "tool_calls": tool_calls_log}

def chat(prompt: str, provider: str | None = None, model: str | None = None, mode: str | None = None) -> dict[str, Any]:
    """Unified local-first chat router honoring AIDEVEN_SOVEREIGN_LOCAL_ONLY and all configured .env providers."""
    chosen = (provider or os.getenv("AIDEVEN_ACTIVE_PROVIDER") or "ollama").strip().lower()
    if not is_sovereign_local_only():
        if chosen == "gemini":
            return chat_gemini(prompt, model=model)
        if chosen == "anthropic":
            from nexus.core.env_providers import call_anthropic
            from copilot.deven_mind import audit_deven_alignment
            res = call_anthropic(prompt, system=load_system_prompt(), model=model)
            if res.get("ok"):
                res["deven_alignment"] = audit_deven_alignment(res.get("text", ""))
            return res
        if chosen in ("openai", "xai", "deepseek", "mistral", "openrouter", "ollama_cloud"):
            from nexus.core.env_providers import call_openai_compat
            from copilot.deven_mind import audit_deven_alignment
            res = call_openai_compat(chosen, prompt, system=load_system_prompt(), model=model)
            if res.get("ok"):
                res["deven_alignment"] = audit_deven_alignment(res.get("text", ""))
            return res
    return chat_ollama(prompt, model=model, mode=mode)


def auto_route_skill(prompt: str) -> dict[str, Any] | None:
    """Deterministically detect user intent and auto-run the matching read-only skill tool."""
    import re
    low = (prompt or "").strip().lower()
    if not low:
        return None

    routes: list[tuple[tuple[str, ...], str, str, dict[str, Any]]] = [
        (("offline", "uptime", "site status", "client sites", "websites up"), "bandwidth_guardian", "get_offline_products", {}),
        (("email health", "dead email", "bounce shield", "mx verify", "suppressed email"), "email_deliverability_shield", "email_health_report", {}),
        (("cashflow", "hunt leads", "warm leads", "48h audit", "rapid cashflow"), "rapid_cashflow_hunter", "hunt_rapid_cashflow_leads", {"limit": 10}),
        (("revenue", "earned", "unpaid", "overdue", "invoice summary", "financial"), "financial_invoice_pack", "get_revenue_metrics", {}),
        (("travellounge", "travel lounge", "jhugroo", "pravin", "leena"), "travellounge", "tl_health_check", {}),
        (("binance", "btc", "crypto", "portfolio"), "local_quant_lab", "get_binance_portfolio", {}),
        (("job application", "applications", "job hunt"), "job_application_desk", "list_applications", {}),
        (("skill drift", "audit ui", "code quality", "ui/ux audit"), "code_quality_guardian", "check_doc_and_skill_drift", {}),
        (("operating manual", "human manual", "rule 07", "rule 84"), "human_operating_manual", "search_human_manual", {"query": "", "limit": 5}),
        (("tiktok", "viral video", "short video script"), "tiktok-viral-video-factory", "generate_tiktok_script", {"product_name": prompt[:80]}),
        (("ebook funnel", "lose weight"), "ebook-sales-funnel-engine", "generate_ebook_sales_funnel", {"ebook_title": prompt[:80]}),
    ]

    for keywords, skill_name, tool_name, kwargs in routes:
        if any(k in low for k in keywords):
            try:
                out = run_tool(skill_name, tool_name, **kwargs)
                return {"skill": skill_name, "tool": tool_name, "result": out.get("result")}
            except Exception as exc:
                return {"skill": skill_name, "tool": tool_name, "error": str(exc)}

    if any(k in low for k in ("osint", "lookup domain", "check domain", "enrich")):
        m = re.search(r"\b([a-z0-9-]+\.(?:mu|com|org|net|io|ai|co))\b", low)
        if m:
            try:
                out = run_tool("osint", "osint_single_entity", domain=m.group(1))
                return {"skill": "osint", "tool": "osint_single_entity", "result": out.get("result")}
            except Exception as exc:
                return {"skill": "osint", "tool": "osint_single_entity", "error": str(exc)}

    return None
