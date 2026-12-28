#!/usr/bin/env python3
"""
aiDeven — Interactive First-Run Setup Wizard
--------------------------------------------
Walks through every optional key, token, AI mode, and white-label setting
step-by-step. Runs purely locally in the terminal (masked input via getpass),
never echoes secret values, preserves existing `.env` keys when Enter is pressed,
and ends with a safe pre-flight readiness check.

Usage:
  python scripts/first_run_setup.py           # interactive wizard
  python scripts/first_run_setup.py --check   # read-only readiness check only
"""
from __future__ import annotations

import argparse
from getpass import getpass
import json
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

ENV_PATH = ROOT_DIR / ".env"
TENANT_PATH = ROOT_DIR / "tenant_config.json"
TENANT_EXAMPLE = ROOT_DIR / "tenant_config.example.json"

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
    ("SMTP_HOST", "SMTP host (e.g. smtp.gmail.com)", False),
    ("SMTP_PORT", "SMTP port (default 587)", False),
    ("SMTP_USER", "SMTP username / email", False),
    ("SMTP_PASS", "SMTP password / app password", True),
    ("TELEGRAM_BOT_TOKEN", "Telegram bot token (optional alerts)", True),
    ("TELEGRAM_CHAT_ID", "Telegram chat ID", False),
]

PLATFORM_KEY_PROMPTS = [
    ("GUMROAD_ACCESS_TOKEN", "Gumroad access token"),
    ("GITHUB_TOKEN", "GitHub personal access token"),
    ("CLOUDFLARE_API_TOKEN", "Cloudflare API token"),
    ("VERCEL_TOKEN", "Vercel token"),
    ("RENDER_API_KEY", "Render API key"),
    ("RESEND_API_KEY", "Resend API key"),
    ("SUPABASE_URL", "Supabase URL"),
    ("SUPABASE_KEY", "Supabase key"),
    ("BLUEHOST_CPANEL_HOST", "Bluehost cPanel host"),
    ("BLUEHOST_CPANEL_USER", "Bluehost cPanel user"),
    ("BLUEHOST_CPANEL_TOKEN", "Bluehost cPanel API token"),
]


def _read_env_map(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    if not path.is_file():
        return data
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        data[k.strip()] = v.strip()
    return data


def _write_env_map(path: Path, data: dict[str, str]) -> None:
    lines = [
        "# aiDeven local environment config (NEVER commit this file to git)",
        *(f"{k}={v}" for k, v in data.items()),
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def _prompt_value(label: str, existing: str, secret: bool = False) -> str:
    hint = "[set — Enter to keep]" if existing else "[Enter to skip]"
    prompt = f"  {label} {hint}: "
    raw = getpass(prompt) if secret else input(prompt)
    val = raw.strip()
    return val if val else existing


def _step_mode(env: dict[str, str]) -> None:
    print("\n[Step 1/5] Runtime & AI Sovereignty Mode")
    env["AIDEVEN_ENV"] = _prompt_value("Environment (development|production)", env.get("AIDEVEN_ENV", "development"))
    local_only = _prompt_value(
        "Local-only offline AI? (true|false)",
        env.get("AIDEVEN_SOVEREIGN_LOCAL_ONLY", "true"),
    ).lower()
    env["AIDEVEN_SOVEREIGN_LOCAL_ONLY"] = "true" if local_only in ("1", "true", "yes", "y") else "false"
    env["AIDEVEN_ACTIVE_PROVIDER"] = _prompt_value(
        "Active AI provider (ollama|gemini|openai|anthropic|xai|deepseek|mistral|openrouter|ollama_cloud)",
        env.get("AIDEVEN_ACTIVE_PROVIDER", "ollama"),
    ).lower()
    env["OLLAMA_BASE_URL"] = _prompt_value(
        "Local Ollama base URL",
        env.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
    )
    env["AIDEVEN_CREATOR_OVERRIDE"] = _prompt_value(
        "Allow Creator Override safety bypass? (false recommended)",
        env.get("AIDEVEN_CREATOR_OVERRIDE", "false"),
    ).lower()


def _step_keys(title: str, prompts: list[tuple], env: dict[str, str]) -> None:
    print(f"\n{title} (masked input — press Enter to skip/keep)")
    for item in prompts:
        key, label = item[0], item[1]
        is_secret = item[2] if len(item) > 2 else True
        val = _prompt_value(label, env.get(key, ""), secret=is_secret)
        if val:
            env[key] = val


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
    settlement["currency"] = _prompt_value("Currency (e.g. MUR, USD)", str(settlement.get("currency", "MUR")))
    TENANT_PATH.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _print_readiness() -> None:
    from nexus.core.ops_readiness import check_env_readiness
    from nexus.data.migrations import run_db_migrations

    print("\n[Pre-Flight] Running idempotent DB migrations & readiness check...")
    mig = run_db_migrations(create_backup=True)
    print(f"  Migrations: version={mig['current_version']}, applied_now={mig['applied_now']}")
    info = check_env_readiness()
    print(json.dumps(info, indent=2))
    print("\nSetup complete. Start with: python start.py  (or G:\\START_AIDEVEN.bat on USB)")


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
    _step_keys("[Step 3/5] Email & Messaging Keys", COMMS_KEY_PROMPTS, env)
    _step_keys("[Step 4/5] Commerce & Hosting Platform Tokens", PLATFORM_KEY_PROMPTS, env)
    _write_env_map(ENV_PATH, env)
    _step_tenant()
    _print_readiness()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
