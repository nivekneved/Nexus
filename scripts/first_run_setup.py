#!/usr/bin/env python3
"""
aiDeven — Interactive First-Run Setup Wizard
--------------------------------------------
Walks through runtime mode, safe DB path, AI provider keys, multiple email
accounts (SMTP/IMAP), platform tokens, and white-label tenant config.
Uses masked terminal input (`getpass`), quotes special characters for `.env`,
writes config atomically, validates inputs, and runs migrations + pre-flight.

Usage:
  python scripts/first_run_setup.py           # interactive wizard
  python scripts/first_run_setup.py --check   # read-only readiness check only
"""
from __future__ import annotations

import argparse
from getpass import getpass
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlparse

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

ENV_PATH = ROOT_DIR / ".env"
TENANT_PATH = ROOT_DIR / "tenant_config.json"
TENANT_EXAMPLE = ROOT_DIR / "tenant_config.example.json"

_VALID_ENVS = ("development", "production")
_VALID_PROVIDERS = ("ollama", "gemini", "openai", "anthropic", "xai", "deepseek", "mistral", "openrouter", "ollama_cloud")

LLM_KEY_PROMPTS = [
    ("GEMINI_API_KEY", "Google Gemini API key"),
    ("OPENAI_API_KEY", "OpenAI (ChatGPT) API key"),
    ("ANTHROPIC_API_KEY", "Anthropic (Claude) API key"),
    ("XAI_API_KEY", "xAI (Grok) API key"),
    ("DEEPSEEK_API_KEY", "DeepSeek API key"),
    ("MISTRAL_API_KEY", "Mistral API key"),
    ("OPENROUTER_API_KEY", "OpenRouter API key"),
    ("OLLAMA_API_KEY", "Ollama Cloud API key"),
]

COMMS_KEY_PROMPTS = [
    ("TELEGRAM_BOT_TOKEN", "Telegram bot token (optional alerts)", True),
    ("TELEGRAM_CHAT_ID", "Telegram chat ID", False),
]

PLATFORM_KEY_PROMPTS = [
    ("GUMROAD_ACCESS_TOKEN", "Gumroad access token"),
    ("GUMROAD_STORE_SLUG", "Gumroad store slug (optional)", False),
    ("GITHUB_TOKEN", "GitHub personal access token"),
    ("CLOUDFLARE_API_TOKEN", "Cloudflare API token"),
    ("VERCEL_TOKEN", "Vercel token"),
    ("RENDER_API_KEY", "Render API key"),
    ("RESEND_API_KEY", "Resend API key"),
    ("SUPABASE_URL", "Supabase URL"),
    ("SUPABASE_KEY", "Supabase key"),
    ("BLUEHOST_CPANEL_HOST", "Bluehost cPanel host", False),
    ("BLUEHOST_CPANEL_USER", "Bluehost cPanel user", False),
    ("BLUEHOST_CPANEL_TOKEN", "Bluehost cPanel API token"),
]


def _default_db_path() -> str:
    local_app = os.getenv("LOCALAPPDATA", "").strip()
    if local_app and "onedrive" in str(ROOT_DIR).lower():
        return str(Path(local_app) / "aiDeven" / "mau.db")
    return str(ROOT_DIR / "local_ai" / "mau.db")


def _read_env_map(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    if not path.is_file():
        return data
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        val = v.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
            val = val[1:-1].replace('\\"', '"').replace("\\\\", "\\")
        data[k.strip()] = val
    return data


def _format_env_value(val: str) -> str:
    if any(ch in val for ch in (" ", "\t", "#", '"', "'", "=", ";")):
        escaped = val.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return val


def _atomic_write_text(path: Path, content: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, path)


def _write_env_map(path: Path, data: dict[str, str]) -> None:
    lines = [
        "# aiDeven local environment config (NEVER commit this file to git)",
        *(f"{k}={_format_env_value(str(v))}" for k, v in data.items()),
        "",
    ]
    _atomic_write_text(path, "\n".join(lines))


def _prompt_value(label: str, existing: str, secret: bool = False) -> str:
    hint = "[set — Enter to keep]" if existing else "[Enter to skip]"
    prompt = f"  {label} {hint}: "
    raw = getpass(prompt) if secret else input(prompt)
    val = raw.strip()
    return val if val else existing


def _prompt_choice(label: str, existing: str, valid: tuple[str, ...]) -> str:
    default = existing if existing in valid else valid[0]
    while True:
        val = _prompt_value(f"{label} ({'|'.join(valid)})", default).lower()
        if val in valid:
            return val
        print(f"    Invalid value '{val}'. Choose one of: {', '.join(valid)}")


def _prompt_url(label: str, existing: str) -> str:
    while True:
        val = _prompt_value(label, existing)
        if not val:
            return ""
        parsed = urlparse(val)
        if parsed.scheme in ("http", "https") and parsed.netloc:
            return val
        print("    Invalid URL. Include http:// or https:// and a host.")


def _prompt_port(label: str, existing: str) -> str:
    while True:
        val = _prompt_value(label, existing)
        if not val:
            return ""
        if val.isdigit() and 1 <= int(val) <= 65535:
            return val
        print("    Invalid port. Enter a number between 1 and 65535.")


def _step_mode(env: dict[str, str]) -> None:
    print("\n[Step 1/5] Runtime, Database Path & AI Sovereignty Mode")
    env["AIDEVEN_ENV"] = _prompt_choice("Environment", env.get("AIDEVEN_ENV", "development"), _VALID_ENVS)
    local_only = _prompt_choice(
        "Local-only offline AI?",
        env.get("AIDEVEN_SOVEREIGN_LOCAL_ONLY", "true"),
        ("true", "false"),
    )
    env["AIDEVEN_SOVEREIGN_LOCAL_ONLY"] = local_only
    env["AIDEVEN_ACTIVE_PROVIDER"] = _prompt_choice(
        "Active AI provider",
        env.get("AIDEVEN_ACTIVE_PROVIDER", "ollama"),
        _VALID_PROVIDERS,
    )
    env["OLLAMA_BASE_URL"] = _prompt_url(
        "Local Ollama base URL",
        env.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
    )
    env["MAU_DB_PATH"] = _prompt_value(
        "SQLite DB path (keep outside OneDrive)",
        env.get("MAU_DB_PATH") or _default_db_path(),
    )
    env["AIDEVEN_CREATOR_OVERRIDE"] = _prompt_choice(
        "Allow Creator Override bypass?",
        env.get("AIDEVEN_CREATOR_OVERRIDE", "false"),
        ("false", "true"),
    )


def _step_keys(title: str, prompts: list[tuple], env: dict[str, str]) -> None:
    print(f"\n{title} (masked input — press Enter to skip/keep)")
    for item in prompts:
        key, label = item[0], item[1]
        is_secret = item[2] if len(item) > 2 else True
        val = _prompt_value(label, env.get(key, ""), secret=is_secret)
        if val:
            env[key] = val


def _step_emails(env: dict[str, str]) -> None:
    print("\n[Step 3/5] Email Accounts (SMTP/IMAP) & Messaging")
    idx = 1
    while True:
        user_key = f"EMAIL_USER_{idx}"
        pass_key = f"EMAIL_PASS_{idx}"
        smtp_key = f"EMAIL_SMTP_HOST_{idx}"
        imap_key = f"EMAIL_IMAP_HOST_{idx}"
        existing_user = env.get(user_key, "")
        label = f"Email account #{idx} address" + (" (Enter to finish)" if idx > 1 and not existing_user else "")
        addr = _prompt_value(label, existing_user)
        if not addr:
            if idx == 1:
                break
            break
        env[user_key] = addr
        if idx == 1:
            env.setdefault("SMTP_USER", addr)
        pw = _prompt_value(f"Email #{idx} password / app password", env.get(pass_key, ""), secret=True)
        if pw:
            env[pass_key] = pw
            if idx == 1:
                env.setdefault("SMTP_PASS", pw)
        smtp_host = _prompt_value(f"Email #{idx} SMTP host", env.get(smtp_key, env.get("SMTP_HOST", "smtp.gmail.com") if idx == 1 else "smtp.gmail.com"))
        if smtp_host:
            env[smtp_key] = smtp_host
            if idx == 1:
                env["SMTP_HOST"] = smtp_host
        imap_host = _prompt_value(f"Email #{idx} IMAP host", env.get(imap_key, "imap.gmail.com"))
        if imap_host:
            env[imap_key] = imap_host
        if idx == 1:
            env["SMTP_PORT"] = _prompt_port("Primary SMTP port", env.get("SMTP_PORT", "587"))
        more = input("  Add another email account? [y/N]: ").strip().lower()
        if more not in ("y", "yes"):
            break
        idx += 1
    _step_keys("  Optional messaging alerts", COMMS_KEY_PROMPTS, env)


def _step_tenant() -> None:
    print("\n[Step 5/5] White-Label Brand & Primary Settlement (tenant_config.json)")
    if TENANT_PATH.is_file():
        cfg = json.loads(TENANT_PATH.read_text(encoding="utf-8"))
    elif TENANT_EXAMPLE.is_file():
        cfg = json.loads(TENANT_EXAMPLE.read_text(encoding="utf-8"))
    else:
        cfg = {"brand": {}, "settlement": {}, "issuers": {}}
    brand = cfg.setdefault("brand", {})
    settlement = cfg.setdefault("settlement", {})

    brand["app_name"] = _prompt_value("App name", str(brand.get("app_name", "aiDeven")))
    brand["operator_name"] = _prompt_value("Operator full name", str(brand.get("operator_name", "")))
    settlement["bank_name"] = _prompt_value("Primary bank name", str(settlement.get("bank_name", "")))
    settlement["account_holder"] = _prompt_value("Primary account holder", str(settlement.get("account_holder", "")))
    settlement["account_number"] = _prompt_value("Primary account number", str(settlement.get("account_number", "")))
    settlement["swift"] = _prompt_value("SWIFT/BIC", str(settlement.get("swift", "")))
    settlement["juice_phone"] = _prompt_value("Mobile payment / Juice phone (optional)", str(settlement.get("juice_phone", "")))
    settlement["currency"] = _prompt_value("Currency (e.g. MUR, USD)", str(settlement.get("currency", "MUR")))
    _atomic_write_text(TENANT_PATH, json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")


def _print_readiness(db_path: str | None = None) -> None:
    if db_path:
        os.environ["MAU_DB_PATH"] = db_path
    from nexus.core.ops_readiness import check_env_readiness
    from nexus.data.migrations import run_db_migrations

    print("\n[Pre-Flight] Running idempotent DB migrations & readiness check...")
    mig = run_db_migrations(create_backup=True)
    print(f"  Migrations: version={mig['current_version']}, applied_now={mig['applied_now']}")
    info = check_env_readiness()
    print(json.dumps(info, indent=2))
    print("\nSetup complete. Start with: python start.py")


def main() -> int:
    parser = argparse.ArgumentParser(description="aiDeven interactive first-run setup wizard")
    parser.add_argument("--check", action="store_true", help="Run read-only readiness check only")
    args = parser.parse_args()

    if args.check:
        from nexus.core.ops_readiness import check_env_readiness
        print(json.dumps(check_env_readiness(), indent=2))
        return 0

    print("=" * 64)
    print("  aiDeven — First-Run Setup Wizard (Local & Masked Input)")
    print("=" * 64)
    env = _read_env_map(ENV_PATH)
    _step_mode(env)
    _step_keys("[Step 2/5] Cloud AI Provider Keys", LLM_KEY_PROMPTS, env)
    _step_emails(env)
    _step_keys("[Step 4/5] Commerce & Hosting Platform Tokens", PLATFORM_KEY_PROMPTS, env)
    _write_env_map(ENV_PATH, env)
    _step_tenant()
    _print_readiness(env.get("MAU_DB_PATH"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
