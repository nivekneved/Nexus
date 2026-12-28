"""
Shared .env Settings Schema, Masking & Atomic Persistence Helpers
---------------------------------------------------------------
Single source of truth used by both `/api/system/settings` (Settings UI)
and `scripts/first_run_setup.py` (CLI wizard). Never exposes raw secrets.
"""
from __future__ import annotations

import os
from pathlib import Path
import threading
from typing import Any
from urllib.parse import urlparse

from nexus.core.db_path import ROOT_DIR

ENV_PATH = ROOT_DIR / ".env"
_ENV_LOCK = threading.Lock()

VALID_ENVS = ("development", "production")
VALID_PROVIDERS = (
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

# (key, label, group, is_secret, placeholder)
SETTINGS_SCHEMA: tuple[tuple[str, str, str, bool, str], ...] = (
    # Runtime & AI Mode
    ("AIDEVEN_ENV", "Environment (development | production)", "runtime", False, "development"),
    ("AIDEVEN_SOVEREIGN_LOCAL_ONLY", "Local-only offline AI (true | false)", "runtime", False, "true"),
    ("AIDEVEN_ACTIVE_PROVIDER", "Active AI provider", "runtime", False, "ollama"),
    ("OLLAMA_BASE_URL", "Local Ollama base URL", "runtime", False, "http://127.0.0.1:11434"),
    ("OLLAMA_MODEL", "Default local Ollama model", "runtime", False, "qwen2.5:3b"),
    ("MAU_DB_PATH", "SQLite DB path (keep outside OneDrive)", "runtime", False, "C:\\Users\\You\\AppData\\Local\\aiDeven\\mau.db"),
    ("AIDEVEN_CREATOR_OVERRIDE", "Allow Creator Override bypass (false recommended)", "runtime", False, "false"),
    # Cloud AI Provider Keys
    ("GEMINI_API_KEY", "Google Gemini API key", "ai_keys", True, "AIza..."),
    ("OPENAI_API_KEY", "OpenAI (ChatGPT) API key", "ai_keys", True, "sk-..."),
    ("ANTHROPIC_API_KEY", "Anthropic (Claude) API key", "ai_keys", True, "sk-ant-..."),
    ("XAI_API_KEY", "xAI (Grok) API key", "ai_keys", True, "xai-..."),
    ("DEEPSEEK_API_KEY", "DeepSeek API key", "ai_keys", True, "sk-..."),
    ("MISTRAL_API_KEY", "Mistral API key", "ai_keys", True, ""),
    ("OPENROUTER_API_KEY", "OpenRouter API key", "ai_keys", True, "sk-or-..."),
    ("OLLAMA_API_KEY", "Ollama Cloud API key", "ai_keys", True, ""),
    # Email Accounts & Messaging
    ("USER_EMAIL", "Primary operator email", "email_comms", False, "you@example.com"),
    ("USER_PHONE", "Primary operator phone", "email_comms", False, "+230XXXXXXXX"),
    ("SMTP_HOST", "Primary SMTP host", "email_comms", False, "smtp.gmail.com"),
    ("SMTP_PORT", "Primary SMTP port", "email_comms", False, "587"),
    ("SMTP_USER", "Primary SMTP username", "email_comms", False, "you@example.com"),
    ("SMTP_PASS", "Primary SMTP password / app password", "email_comms", True, ""),
    ("EMAIL_USER_1", "Email account #1 address", "email_comms", False, "you@example.com"),
    ("EMAIL_PASS_1", "Email account #1 app password", "email_comms", True, ""),
    ("EMAIL_SMTP_HOST_1", "Email account #1 SMTP host", "email_comms", False, "smtp.gmail.com"),
    ("EMAIL_IMAP_HOST_1", "Email account #1 IMAP host", "email_comms", False, "imap.gmail.com"),
    ("EMAIL_USER_2", "Email account #2 address", "email_comms", False, ""),
    ("EMAIL_PASS_2", "Email account #2 app password", "email_comms", True, ""),
    ("EMAIL_SMTP_HOST_2", "Email account #2 SMTP host", "email_comms", False, "smtp.gmail.com"),
    ("EMAIL_IMAP_HOST_2", "Email account #2 IMAP host", "email_comms", False, "imap.gmail.com"),
    ("TELEGRAM_BOT_TOKEN", "Telegram bot token", "email_comms", True, ""),
    ("TELEGRAM_CHAT_ID", "Telegram chat ID", "email_comms", False, ""),
    # Commerce & Hosting Tokens
    ("GUMROAD_ACCESS_TOKEN", "Gumroad access token", "platforms", True, ""),
    ("GUMROAD_STORE_SLUG", "Gumroad store slug", "platforms", False, ""),
    ("GITHUB_TOKEN", "GitHub personal access token", "platforms", True, "ghp_..."),
    ("CLOUDFLARE_API_TOKEN", "Cloudflare API token", "platforms", True, ""),
    ("VERCEL_TOKEN", "Vercel token", "platforms", True, ""),
    ("RENDER_API_KEY", "Render API key", "platforms", True, ""),
    ("RESEND_API_KEY", "Resend API key", "platforms", True, "re_..."),
    ("SUPABASE_URL", "Supabase URL", "platforms", False, "https://your-project.supabase.co"),
    ("SUPABASE_KEY", "Supabase anon / publishable key", "platforms", True, ""),
    ("BLUEHOST_CPANEL_HOST", "Bluehost cPanel host", "platforms", False, ""),
    ("BLUEHOST_CPANEL_USER", "Bluehost cPanel user", "platforms", False, ""),
    ("BLUEHOST_CPANEL_TOKEN", "Bluehost cPanel API token", "platforms", True, ""),
)

_SCHEMA_MAP = {k: (label, group, is_secret, ph) for k, label, group, is_secret, ph in SETTINGS_SCHEMA}


def read_env_map(path: Path | None = None) -> dict[str, str]:
    target = path or ENV_PATH
    data: dict[str, str] = {}
    if not target.is_file():
        return data
    for raw in target.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        val = v.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
            val = val[1:-1].replace('\\"', '"').replace("\\\\", "\\")
        data[k.strip()] = val
    return data


def format_env_value(val: str) -> str:
    if any(ch in val for ch in (" ", "\t", "#", '"', "'", "=", ";")):
        escaped = val.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return val


def atomic_write_text(path: Path, content: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, path)


def write_env_map(data: dict[str, str], path: Path | None = None) -> None:
    target = path or ENV_PATH
    lines = [
        "# aiDeven local environment config (NEVER commit this file to git)",
        *(f"{k}={format_env_value(str(v))}" for k, v in data.items()),
        "",
    ]
    atomic_write_text(target, "\n".join(lines))


def mask_secret(val: str) -> str:
    if not val:
        return ""
    if len(val) <= 4:
        return "••••"
    return f"••••{val[-4:]}"


def validate_setting(key: str, val: str) -> str | None:
    """Return error message if invalid, else None."""
    if not val:
        return None
    if key == "AIDEVEN_ENV" and val.lower() not in VALID_ENVS:
        return f"AIDEVEN_ENV must be one of: {', '.join(VALID_ENVS)}"
    if key == "AIDEVEN_ACTIVE_PROVIDER" and val.lower() not in VALID_PROVIDERS:
        return f"AIDEVEN_ACTIVE_PROVIDER must be one of: {', '.join(VALID_PROVIDERS)}"
    if key == "OLLAMA_BASE_URL":
        p = urlparse(val)
        if p.scheme not in ("http", "https") or not p.netloc:
            return "OLLAMA_BASE_URL must be a valid http:// or https:// URL"
    if key == "SMTP_PORT" and (not val.isdigit() or not (1 <= int(val) <= 65535)):
        return "SMTP_PORT must be a number between 1 and 65535"
    return None


def get_settings_payload() -> dict[str, Any]:
    """Return grouped settings metadata without ever leaking raw secrets."""
    with _ENV_LOCK:
        env = read_env_map()
    fields: list[dict[str, Any]] = []
    for key, label, group, is_secret, placeholder in SETTINGS_SCHEMA:
        actual = env.get(key) if key in env else os.getenv(key, "")
        actual = str(actual or "")
        fields.append({
            "key": key,
            "label": label,
            "group": group,
            "secret": is_secret,
            "placeholder": placeholder,
            "is_set": bool(actual),
            "masked": mask_secret(actual) if is_secret else "",
            "value": "" if is_secret else actual,
        })
    return {"ok": True, "fields": fields, "valid_providers": list(VALID_PROVIDERS)}


def save_settings_updates(updates: dict[str, str], clear_keys: list[str] | None = None) -> dict[str, Any]:
    """Validate and atomically persist updated .env settings + update os.environ."""
    clear_set = {k for k in (clear_keys or []) if k in _SCHEMA_MAP}
    errors: list[str] = []
    sanitized: dict[str, str] = {}

    for key, raw_val in (updates or {}).items():
        if key not in _SCHEMA_MAP:
            continue
        val = str(raw_val or "").strip()
        err = validate_setting(key, val)
        if err:
            errors.append(err)
            continue
        sanitized[key] = val

    if errors:
        return {"ok": False, "errors": errors}

    changed: list[str] = []
    with _ENV_LOCK:
        env = read_env_map()
        for key in clear_set:
            if key in env:
                env.pop(key, None)
            os.environ.pop(key, None)
            changed.append(key)
        for key, val in sanitized.items():
            _, _, is_secret, _ = _SCHEMA_MAP[key]
            if is_secret and not val:
                continue  # blank secret input preserves existing secret
            env[key] = val
            os.environ[key] = val
            changed.append(key)
        write_env_map(env)
    return {"ok": True, "updated_keys": sorted(set(changed))}
