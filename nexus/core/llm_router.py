"""
Deterministic Multi-Provider Health Probe & Fallback Router (#7 & #8)
---------------------------------------------------------------------
Never prints secret values. Strictly honors AIDEVEN_SOVEREIGN_LOCAL_ONLY=true.
"""
from __future__ import annotations

import os
import time
from typing import Any

from nexus.core.env_providers import (
    SUPPORTED_LLM_PROVIDERS,
    call_anthropic,
    call_openai_compat,
)
from nexus.core.http_pool import http_get

_PROVIDER_KEY_ENV: dict[str, str] = {
    "gemini": "GEMINI_API_KEY",
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "xai": "XAI_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
    "mistral": "MISTRAL_API_KEY",
    "openrouter": "OPENROUTER_API_KEY",
    "ollama_cloud": "OLLAMA_API_KEY",
}


def _local_only_active() -> bool:
    return os.getenv("AIDEVEN_SOVEREIGN_LOCAL_ONLY", "").strip().lower() in ("1", "true", "yes")


def probe_llm_provider_health(provider: str = "ollama") -> dict[str, Any]:
    """Check whether a provider is ready, missing a key, blocked, or offline."""
    p = (provider or "ollama").strip().lower()
    if p not in SUPPORTED_LLM_PROVIDERS:
        return {"ok": False, "provider": p, "status": "unsupported", "error": f"Unknown provider '{p}'"}

    if p == "ollama":
        base = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
        t0 = time.perf_counter()
        try:
            r = http_get(f"{base}/api/tags", timeout=3.0)
            ms = round((time.perf_counter() - t0) * 1000.0, 1)
            models = [m.get("name") for m in (r.json().get("models") or [])] if r.status_code == 200 else []
            return {
                "ok": r.status_code == 200,
                "provider": "ollama",
                "status": "ready" if r.status_code == 200 else f"http_{r.status_code}",
                "latency_ms": ms,
                "model_count": len(models),
            }
        except Exception as exc:
            return {"ok": False, "provider": "ollama", "status": "offline", "error": str(exc)[:180]}

    if _local_only_active():
        return {"ok": False, "provider": p, "status": "blocked_local_only", "blocked_local_only": True}

    env_key = _PROVIDER_KEY_ENV.get(p, "")
    has_key = bool((os.getenv(env_key) or "").strip())
    if p == "gemini" and not has_key:
        has_key = bool((os.getenv("GOOGLE_API_KEY") or "").strip())
    if not has_key:
        return {"ok": False, "provider": p, "status": "missing_key", "env_key": env_key}
    return {"ok": True, "provider": p, "status": "key_configured", "env_key": env_key}


def chat_with_fallback(
    prompt: str,
    provider_order: list[str] | tuple[str, ...] = ("ollama", "gemini", "openai", "anthropic"),
    system: str = "",
) -> dict[str, Any]:
    """Try providers in deterministic order; honor local-only mode and record every attempt."""
    local_only = _local_only_active()
    attempts: list[dict[str, Any]] = []

    for raw in provider_order:
        p = (raw or "").strip().lower()
        if p not in SUPPORTED_LLM_PROVIDERS:
            attempts.append({"provider": p, "ok": False, "reason": "unsupported"})
            continue
        if local_only and p != "ollama":
            attempts.append({"provider": p, "ok": False, "reason": "blocked_local_only"})
            continue

        t0 = time.perf_counter()
        if p == "ollama":
            from copilot.runtime import chat_ollama
            res = chat_ollama(prompt)
        elif p == "gemini":
            from copilot.runtime import chat_gemini
            res = chat_gemini(prompt)
        elif p == "anthropic":
            res = call_anthropic(prompt, system=system)
        else:
            res = call_openai_compat(p, prompt, system=system)

        ms = round((time.perf_counter() - t0) * 1000.0, 1)
        if res.get("ok"):
            attempts.append({"provider": p, "ok": True, "latency_ms": ms})
            res["used_provider"] = p
            res["latency_ms"] = res.get("latency_ms", ms)
            res["attempts"] = attempts
            return res
        attempts.append({"provider": p, "ok": False, "latency_ms": ms, "reason": str(res.get("error") or "failed")[:180]})

    return {
        "ok": False,
        "error": "All providers in fallback order failed or were blocked.",
        "attempts": attempts,
    }
