"""Unified Provider & Key Registry — makes all configured .env keys safely discoverable across aiDeven."""
from __future__ import annotations
import logging

import os
from pathlib import Path
import re
import time
from typing import Any
from urllib.parse import urlencode

from dotenv import load_dotenv
import httpx
from nexus.core.http_pool import get_http_client, http_get, http_post

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(ROOT_DIR / ".env", override=False)


def _has(*keys: str) -> bool:
    return all(bool((os.getenv(k) or "").strip()) for k in keys)


def get_configured_providers() -> dict[str, Any]:
    """Return boolean availability of all .env-configured providers (never exposes secret values)."""
    load_dotenv(ROOT_DIR / ".env", override=False)
    from nexus.core.db_path import get_mau_db_path
    import sqlite3
    from contextlib import closing
    wa_auth_dir = ROOT_DIR / "local_ai" / "whatsapp_auth"
    baileys_linked = (wa_auth_dir / "creds.json").exists()
    baileys_msgs = 0
    mau_db = get_mau_db_path()
    if mau_db.exists():
        try:
            with closing(sqlite3.connect(str(mau_db), timeout=5.0)) as conn:
                has_tbl = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='whatsapp_messages'").fetchone()
                if has_tbl:
                    baileys_msgs = conn.execute("SELECT COUNT(*) FROM whatsapp_messages").fetchone()[0]
        except Exception as _exc:
            logging.getLogger(__name__).debug("%s", _exc)
    return {
        "ok": True,
        "llm": {
            "ollama_local": {"configured": True, "base_url": os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")},
            "ollama_cloud": {"configured": _has("OLLAMA_API_KEY"), "model": os.getenv("OLLAMA_CLOUD_MODEL", "qwen2.5:7b")},
            "gemini": {"configured": _has("GEMINI_API_KEY") or _has("GOOGLE_API_KEY"), "model": os.getenv("GEMINI_MODEL", "gemini-2.5-pro")},
            "openai": {"configured": _has("OPENAI_API_KEY"), "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini")},
            "deepseek": {"configured": _has("DEEPSEEK_API_KEY"), "model": os.getenv("DEEPSEEK_MODEL", "deepseek-chat")},
        },
        "messaging": {
            "smtp_primary": {"configured": _has("EMAIL_USER", "EMAIL_PASSWORD"), "user": os.getenv("EMAIL_USER", "")},
            "smtp_secondary": {"configured": _has("EMAIL_USER_2", "EMAIL_PASS_2"), "user": os.getenv("EMAIL_USER_2", "")},
            "resend": {"configured": _has("RESEND_API_KEY")},
            "green_api": {"configured": _has("GREEN_API_INSTANCE_ID", "GREEN_API_TOKEN"), "instance_id": os.getenv("GREEN_API_INSTANCE_ID", "")},
            "baileys_whatsapp": {"configured": baileys_linked, "synced_messages": baileys_msgs},
        },
        "platforms": {
            "github": {"configured": _has("GITHUB_TOKEN")},
            "supabase": {"configured": _has("SUPABASE_URL", "SUPABASE_KEY")},
            "gumroad": {"configured": _has("GUMROAD_ACCESS_TOKEN")},
            "amazon_associates": {"configured": _has("AMAZON_ASSOCIATE_TAG"), "tag": os.getenv("AMAZON_ASSOCIATE_TAG", "")},
            "bluehost_cpanel": {
                "configured": _has("BLUEHOST_CPANEL_HOST", "BLUEHOST_CPANEL_USER", "BLUEHOST_CPANEL_API_TOKEN"),
                "host": os.getenv("BLUEHOST_CPANEL_HOST", ""),
                "user": os.getenv("BLUEHOST_CPANEL_USER", ""),
            },
        },
    }


SUPPORTED_LLM_PROVIDERS = (
    "ollama",
    "gemini",
    "openai",
    "anthropic",
    "xai",
    "deepseek",
    "mistral",
    "openrouter",
    "ollama_cloud",
)


def _is_local_only() -> bool:
    return os.getenv("AIDEVEN_SOVEREIGN_LOCAL_ONLY", "").strip().lower() in ("1", "true", "yes")


def call_anthropic(prompt: str, system: str = "", model: str | None = None) -> dict[str, Any]:
    """Call Anthropic Claude via /v1/messages (blocked if AIDEVEN_SOVEREIGN_LOCAL_ONLY=true)."""
    load_dotenv(ROOT_DIR / ".env", override=False)
    if _is_local_only():
        return {
            "ok": False,
            "blocked_local_only": True,
            "error": "Cloud provider 'anthropic' blocked by AIDEVEN_SOVEREIGN_LOCAL_ONLY=true.",
        }
    api_key = (os.getenv("ANTHROPIC_API_KEY") or "").strip()
    if not api_key:
        return {"ok": False, "error": "ANTHROPIC_API_KEY not set in .env"}
    chosen_model = model or os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
    payload: dict[str, Any] = {
        "model": chosen_model,
        "max_tokens": int(os.getenv("ANTHROPIC_MAX_TOKENS", "1024")),
        "messages": [{"role": "user", "content": prompt}],
    }
    if system:
        payload["system"] = system
    t0 = time.perf_counter()
    r = http_post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=45.0,
    )
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    if r.status_code >= 400:
        return {"ok": False, "provider": "anthropic", "model": chosen_model, "status_code": r.status_code, "error": r.text[:300]}
    data = r.json()
    blocks = data.get("content") or []
    text = "".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
    return {"ok": True, "provider": "anthropic", "model": chosen_model, "text": text, "latency_ms": latency_ms}


def call_openai_compat(provider: str, prompt: str, system: str = "", model: str | None = None) -> dict[str, Any]:
    """Call OpenAI, Grok (xAI), DeepSeek, Mistral, OpenRouter, or Ollama Cloud (blocked if AIDEVEN_SOVEREIGN_LOCAL_ONLY=true)."""
    load_dotenv(ROOT_DIR / ".env", override=False)
    if _is_local_only():
        return {
            "ok": False,
            "blocked_local_only": True,
            "error": f"Cloud provider '{provider}' blocked by AIDEVEN_SOVEREIGN_LOCAL_ONLY=true.",
        }
    p = (provider or "").strip().lower()
    cfg = {
        "openai": ("https://api.openai.com/v1/chat/completions", "OPENAI_API_KEY", os.getenv("OPENAI_MODEL", "gpt-4o-mini")),
        "xai": ("https://api.x.ai/v1/chat/completions", "XAI_API_KEY", os.getenv("XAI_MODEL", "grok-3-mini")),
        "deepseek": ("https://api.deepseek.com/chat/completions", "DEEPSEEK_API_KEY", os.getenv("DEEPSEEK_MODEL", "deepseek-chat")),
        "mistral": ("https://api.mistral.ai/v1/chat/completions", "MISTRAL_API_KEY", os.getenv("MISTRAL_MODEL", "mistral-small-latest")),
        "openrouter": ("https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_API_KEY", os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")),
        "ollama_cloud": ("https://ollama.com/api/chat", "OLLAMA_API_KEY", os.getenv("OLLAMA_CLOUD_MODEL", "qwen2.5:7b")),
    }.get(p)
    if not cfg:
        return {"ok": False, "error": f"Unknown provider '{provider}'"}
    url, env_key, default_model = cfg
    api_key = (os.getenv(env_key) or "").strip()
    if not api_key:
        return {"ok": False, "error": f"{env_key} not set in .env"}

    chosen_model = model or default_model
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    t0 = time.perf_counter()
    payload: dict[str, Any] = {"model": chosen_model, "messages": messages, "stream": False}
    if p != "ollama_cloud":
        payload["temperature"] = 0.2
    r = http_post(url, headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}, json=payload, timeout=45.0)
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    if r.status_code >= 400:
        return {"ok": False, "provider": p, "model": chosen_model, "status_code": r.status_code, "error": r.text[:300]}
    data = r.json()
    text = (
        (data.get("choices") or [{}])[0].get("message", {}).get("content")
        or (data.get("message") or {}).get("content")
        or ""
    )
    return {"ok": True, "provider": p, "model": chosen_model, "text": text, "latency_ms": latency_ms}


def send_green_api_whatsapp(phone_or_jid: str, message: str) -> dict[str, Any]:
    """Send a WhatsApp message via Green API using GREEN_API_INSTANCE_ID & GREEN_API_TOKEN."""
    load_dotenv(ROOT_DIR / ".env", override=False)
    inst = (os.getenv("GREEN_API_INSTANCE_ID") or "").strip()
    tok = (os.getenv("GREEN_API_TOKEN") or "").strip()
    if not inst or not tok:
        return {"ok": False, "error": "GREEN_API_INSTANCE_ID / GREEN_API_TOKEN not set"}
    chat_id = phone_or_jid if "@" in phone_or_jid else f"{re.sub(r'\\D', '', phone_or_jid)}@c.us"
    url = f"https://{inst[:4]}.api.greenapi.com/waInstance{inst}/sendMessage/{tok}"
    r = http_post(url, json={"chatId": chat_id, "message": message[:2000]}, timeout=15.0)
    if r.status_code in (200, 201):
        return {"ok": True, "mode": "green_api", "response": r.json()}
    return {"ok": False, "mode": "green_api", "status_code": r.status_code, "error": r.text[:200]}


def build_amazon_affiliate_url(url_or_asin: str) -> str:
    """Build or tag an Amazon product URL with AMAZON_ASSOCIATE_TAG from .env."""
    load_dotenv(ROOT_DIR / ".env", override=False)
    tag = (os.getenv("AMAZON_ASSOCIATE_TAG") or "amazondev044-20").strip()
    raw = (url_or_asin or "").strip()
    if not raw:
        return f"https://www.amazon.com/?{urlencode({'tag': tag})}"
    if raw.startswith("http"):
        sep = "&" if "?" in raw else "?"
        return f"{raw}{sep}{urlencode({'tag': tag})}" if "tag=" not in raw else raw
    return f"https://www.amazon.com/dp/{raw}?{urlencode({'tag': tag})}"


def call_bluehost_cpanel(module: str, function: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Call Bluehost cPanel UAPI using BLUEHOST_CPANEL_* from .env (never exposes token)."""
    load_dotenv(ROOT_DIR / ".env", override=False)
    host = (os.getenv("BLUEHOST_CPANEL_HOST") or "").strip()
    user = (os.getenv("BLUEHOST_CPANEL_USER") or "").strip()
    tok = (os.getenv("BLUEHOST_CPANEL_API_TOKEN") or "").strip()
    if not (host and user and tok):
        return {"ok": False, "error": "BLUEHOST_CPANEL_HOST / USER / API_TOKEN not set in .env"}
    url = f"https://{host}:2083/execute/{module}/{function}"
    r = http_get(url, headers={"Authorization": f"cpanel {user}:{tok}"}, params=params or {}, timeout=15.0)
    if r.status_code >= 400:
        return {"ok": False, "status_code": r.status_code, "error": r.text[:200]}
    body = r.json()
    return {"ok": bool(body.get("status", 1)), "data": body.get("data"), "errors": body.get("errors")}


def _safe_probe(fn: Any) -> dict[str, Any]:
    try:
        return fn()
    except Exception as exc:
        return {"ok": False, "detail": exc.__class__.__name__}


def _check_ai_and_git_providers(client: Any) -> dict[str, dict[str, Any]]:
    results: dict[str, dict[str, Any]] = {}
    if gh := (os.getenv("GITHUB_TOKEN") or "").strip():
        results["github"] = _safe_probe(lambda: (lambda r: {"ok": r.status_code == 200, "status": r.status_code, "detail": r.json().get("login", "") if r.status_code == 200 else r.text[:100]})(client.get("https://api.github.com/user", headers={"Authorization": f"Bearer {gh}", "Accept": "application/vnd.github+json"})))
    if oa := (os.getenv("OPENAI_API_KEY") or "").strip():
        results["openai"] = _safe_probe(lambda: (lambda r: {"ok": r.status_code == 200, "status": r.status_code})(client.get("https://api.openai.com/v1/models", headers={"Authorization": f"Bearer {oa}"})))
    if ds := (os.getenv("DEEPSEEK_API_KEY") or "").strip():
        results["deepseek"] = _safe_probe(lambda: (lambda r: {"ok": r.status_code == 200, "status": r.status_code, "balance": r.json().get("balance_infos", []) if r.status_code == 200 else []})(client.get("https://api.deepseek.com/user/balance", headers={"Authorization": f"Bearer {ds}"})))
    if gem := (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip():
        results["gemini"] = _safe_probe(lambda: (lambda r: {"ok": r.status_code == 200, "status": r.status_code, "models": len(r.json().get("models", [])) if r.status_code == 200 else 0})(client.get("https://generativelanguage.googleapis.com/v1beta/models", params={"key": gem})))
    if ol := (os.getenv("OLLAMA_API_KEY") or "").strip():
        results["ollama_cloud"] = _safe_probe(lambda: (lambda r: {"ok": r.status_code == 200, "status": r.status_code, "models": len(r.json().get("models", [])) if r.status_code == 200 else 0})(client.get("https://ollama.com/api/tags", headers={"Authorization": f"Bearer {ol}"})))
    return results


def _check_comms_and_hosting_providers(client: Any) -> dict[str, dict[str, Any]]:
    results: dict[str, dict[str, Any]] = {}
    gid = (os.getenv("GREEN_API_INSTANCE_ID") or "").strip()
    gtok = (os.getenv("GREEN_API_TOKEN") or "").strip()
    if gid and gtok:
        def _probe_green() -> dict[str, Any]:
            r = client.get(f"https://{gid[:4]}.api.greenapi.com/waInstance{gid}/getStateInstance/{gtok}")
            return {"ok": r.status_code == 200, "status": r.status_code, "state": r.json().get("stateInstance", "") if r.status_code == 200 else ""}
        results["green_api"] = _safe_probe(_probe_green)
    bh_host = (os.getenv("BLUEHOST_CPANEL_HOST") or "").strip()
    bh_user = (os.getenv("BLUEHOST_CPANEL_USER") or "").strip()
    bh_tok = (os.getenv("BLUEHOST_CPANEL_API_TOKEN") or "").strip()
    if bh_host and bh_user and bh_tok:
        def _probe_bh() -> dict[str, Any]:
            r = client.get(f"https://{bh_host}:2083/execute/Email/list_pops", headers={"Authorization": f"cpanel {bh_user}:{bh_tok}"})
            body = r.json() if r.status_code == 200 else {}
            return {"ok": r.status_code == 200 and bool(body.get("status")), "status": r.status_code, "mailboxes": len(body.get("data") or []) if r.status_code == 200 else 0}
        results["bluehost_cpanel"] = _safe_probe(_probe_bh)
    return results


def _check_smtp_providers() -> dict[str, dict[str, Any]]:
    import smtplib
    results: dict[str, dict[str, Any]] = {}
    host = (os.getenv("EMAIL_SMTP_SERVER") or os.getenv("SMTP_SERVER") or "smtp.gmail.com").strip()
    for label, uk, pk in [("smtp_primary", "EMAIL_USER", "EMAIL_PASSWORD"), ("smtp_secondary", "EMAIL_USER_2", "EMAIL_PASS_2")]:
        u = (os.getenv(uk) or "").strip()
        p = (os.getenv(pk) or "").strip()
        if u and p:
            try:
                with smtplib.SMTP_SSL(host, 465, timeout=10) as srv:
                    srv.login(u, p)
                results[label] = {"ok": True, "user": u}
            except Exception as exc:
                results[label] = {"ok": False, "user": u, "detail": exc.__class__.__name__}
    return results


def validate_all_providers() -> dict[str, Any]:
    """On-demand live validation of all configured .env API keys and SMTP logins (zero secrets exposed)."""
    load_dotenv(ROOT_DIR / ".env", override=True)
    client = get_http_client()
    results = {
        **_check_ai_and_git_providers(client),
        **_check_comms_and_hosting_providers(client),
        **_check_smtp_providers(),
    }
    return {"ok": True, "validated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "results": results}
