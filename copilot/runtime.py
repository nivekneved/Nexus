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

import importlib
import inspect
import json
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
    "ip_packager",
    "advisory_engine",
    "workflow_productizer",
    "bandwidth_guardian",
    "rapid_cashflow_hunter",
    "local_quant_lab",
    "micro_saas_factory",
    "digital_ip_monetizer",
    "content_studio",
    "content_monetizer",
    "target_intelligence",
    "kreol_morisien",
    "job_application_desk",
    "storefront_cro_optimizer",
]


def load_system_prompt() -> str:
    if SYSTEM_PROMPT_PATH.exists():
        return SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")
    return "You are aiDeven, Chief of Staff for Karuna Deven Pawaray."


def discover_skills() -> dict[str, dict[str, Any]]:
    """Load all 8 modular skills and their exported TOOLS dictionaries."""
    registry: dict[str, dict[str, Any]] = {}
    for name in SKILL_NAMES:
        skill_dir = SKILLS_DIR / name
        skill_md = skill_dir / "SKILL.md"
        mod = importlib.import_module(f"skills.{name}.tools")
        tools: dict[str, Callable[..., Any]] = getattr(mod, "TOOLS", {})
        registry[name] = {
            "name": name,
            "doc_path": str(skill_md),
            "summary": (skill_md.read_text(encoding="utf-8").splitlines()[0].lstrip("# ") if skill_md.exists() else name),
            "tools": tools,
        }
    return registry


def get_all_tool_callables() -> list[Callable[..., Any]]:
    """Return a flat list of Python functions ready for google-genai function calling."""
    callables: list[Callable[..., Any]] = []
    for info in discover_skills().values():
        callables.extend(info["tools"].values())
    return callables


def run_tool(skill_name: str, tool_name: str, **kwargs: Any) -> dict[str, Any]:
    """Execute a specific skill tool directly (deterministic, local, instant)."""
    skills = discover_skills()
    if skill_name not in skills:
        raise ValueError(f"Unknown skill '{skill_name}'. Available: {list(skills.keys())}")
    tools = skills[skill_name]["tools"]
    if tool_name not in tools:
        raise ValueError(f"Unknown tool '{tool_name}' in '{skill_name}'. Available: {list(tools.keys())}")
    fn = tools[tool_name]
    result = fn(**kwargs)
    return {"ok": True, "skill": skill_name, "tool": tool_name, "result": result}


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


def chat_gemini(prompt: str, model: str | None = None) -> dict[str, Any]:
    """Run an executive prompt with Gemini Pro + automatic function calling over all 8 skills."""
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return {"ok": False, "error": "GEMINI_API_KEY not set in .env. Use --provider ollama or set GEMINI_API_KEY."}
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    model_id = model or os.getenv("GEMINI_MODEL", "gemini-2.5-pro")
    config = types.GenerateContentConfig(
        system_instruction=load_system_prompt(),
        tools=get_all_tool_callables(),
        temperature=0.2,
    )
    resp = client.models.generate_content(model=model_id, contents=prompt, config=config)
    return {"ok": True, "provider": "gemini", "model": model_id, "text": resp.text or ""}


def chat_ollama(prompt: str, model: str | None = None) -> dict[str, Any]:
    """Run an executive prompt against local Ollama with tool calling (100% offline)."""
    base_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    model_id = model or os.getenv("OLLAMA_TOOL_MODEL", "qwen2.5:1.5b")
    msgs: list[dict[str, Any]] = [
        {"role": "system", "content": load_system_prompt()[:3000]},
        {"role": "user", "content": prompt},
    ]
    tool_calls_log: list[dict[str, Any]] = []
    with httpx.Client(timeout=90.0) as client:
        for _ in range(4):
            r = client.post(
                f"{base_url}/api/chat",
                json={"model": model_id, "stream": False, "tools": _ollama_tool_schemas(), "messages": msgs},
            )
            if r.status_code == 400:
                # Some compact local models reject large tool lists — retry cleanly as direct chat
                r = client.post(
                    f"{base_url}/api/chat",
                    json={"model": model_id, "stream": False, "messages": msgs},
                )
            r.raise_for_status()
            msg = r.json().get("message", {})
            tcs = msg.get("tool_calls") or []
            if not tcs:
                return {"ok": True, "provider": "ollama", "model": model_id, "text": msg.get("content", ""), "tool_calls": tool_calls_log}
            msgs.append(msg)
            for tc in tcs:
                fn_name = tc.get("function", {}).get("name", "")
                raw_args = tc.get("function", {}).get("arguments", {})
                if isinstance(raw_args, str):
                    raw_args = json.loads(raw_args) if raw_args.strip().startswith("{") else {}
                if "__" in fn_name:
                    sk, tn = fn_name.split("__", 1)
                    out = run_tool(sk, tn, **(raw_args if isinstance(raw_args, dict) else {}))
                else:
                    out = {"ok": False, "error": f"Invalid tool name {fn_name}"}
                tool_calls_log.append(out)
                msgs.append({"role": "tool", "name": fn_name, "content": json.dumps(out, default=str)})
    return {"ok": True, "provider": "ollama", "model": model_id, "text": "Tool loop limit reached.", "tool_calls": tool_calls_log}
