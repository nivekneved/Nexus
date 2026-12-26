"""Skill 7: micro_saas_factory — 1-Day MVP Specifier & Vercel+Supabase Payment/API-Key Gating Scaffolder."""

from __future__ import annotations

from pathlib import Path
from typing import Any

def specify_mvp(pain_point: str, industry: str = "mauritius_sme", target_price_usd: int = 29) -> dict[str, Any]:
    """Turn a repetitive operational bottleneck into a complete 1-day build spec for a coding agent."""
    spec = {
        "product_name": f"{pain_point} ({industry.title().replace('_', ' ')})",
        "product_concept": f"Single-Purpose Micro-SaaS for {industry}: {pain_point}",
        "product_concept_dict": {
            "title": f"Single-Purpose Micro-SaaS for {industry}: {pain_point}",
            "pain_point": pain_point,
            "industry": industry,
            "target_price_usd": target_price_usd,
        },
        "pricing_model": f"${target_price_usd}/month subscription or Rs {target_price_usd * 46:,} MUR/month (self-serve)",
        "architecture": {
            "frontend": "Single-page React / Vite on Vercel (free/pro tier)",
            "backend": "Stateless API route or FastAPI microservice + Supabase Auth/Postgres (RLS enabled)",
            "billing": "Hosted Checkout (Stripe / PayPal Subscriptions) -> webhook updates `subscriptions.status`",
            "maintenance_budget": "< 30 minutes / month",
        },
        "coding_agent_prompt": (
            f"Build a zero-maintenance single-purpose micro-SaaS solving: '{pain_point}' for {industry}. "
            f"Use React + Supabase (RLS) + Vercel. Gate the core endpoint behind an `x-api-key` or Supabase JWT "
            f"verified against `subscriptions(active=true)`. Include automated unit tests, `.env.example`, and `tenant.config.json`."
        ),
        "launch_checklist": [
            "1. Hand `coding_agent_prompt` to coding agent (do NOT hand-code).",
            "2. Deploy to Vercel + Supabase in < 30 min.",
            "3. Send to 10 warm regional contacts via `rapid_cashflow_hunter`.",
        ],
    }
    return spec

def scaffold_gating_wrapper(product_slug: str, target_dir: str) -> dict[str, Any]:
    """Generate a Vercel + Supabase API-key & subscription gating starter kit."""
    out = Path(target_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    (out / "supabase_gating.sql").write_text(
        f"-- {product_slug}: Subscription & API Key Gating Schema\n"
        "create table if not exists api_licenses (\n"
        "  id uuid primary key default gen_random_uuid(),\n"
        "  customer_email text not null,\n"
        "  api_key_hash text not null unique,\n"
        "  plan text not null default 'starter',\n"
        "  active boolean not null default true,\n"
        "  monthly_quota int not null default 1000,\n"
        "  used_this_month int not null default 0,\n"
        "  created_at timestamptz default now()\n"
        ");\n"
        "alter table api_licenses enable row level security;\n",
        encoding="utf-8",
    )

    (out / "gate_middleware.py").write_text(
        '"""Lightweight API-Key & Subscription Gate (FastAPI + Supabase REST)."""\n'
        "import hashlib, os, httpx\n"
        "from fastapi import Header, HTTPException\n\n"
        "async def require_active_license(x_api_key: str = Header(...)) -> dict:\n"
        "    url = os.getenv('SUPABASE_URL', '').rstrip('/')\n"
        "    key = os.getenv('SUPABASE_SERVICE_KEY', '')\n"
        "    if not url or not key:\n"
        "        raise HTTPException(status_code=503, detail='Licensing backend not configured')\n"
        "    key_hash = hashlib.sha256(x_api_key.encode()).hexdigest()\n"
        "    async with httpx.AsyncClient(timeout=8.0) as c:\n"
        "        r = await c.get(\n"
        "            f'{url}/rest/v1/api_licenses?api_key_hash=eq.{key_hash}&active=eq.true&select=id,plan,monthly_quota,used_this_month',\n"
        "            headers={'apikey': key, 'Authorization': f'Bearer {key}'},\n"
        "        )\n"
        "        rows = r.json() if r.status_code == 200 else []\n"
        "    if not rows:\n"
        "        raise HTTPException(status_code=401, detail='Invalid or inactive license key')\n"
        "    lic = rows[0]\n"
        "    if lic['used_this_month'] >= lic['monthly_quota']:\n"
        "        raise HTTPException(status_code=429, detail='Monthly quota exceeded')\n"
        "    return lic\n",
        encoding="utf-8",
    )
    return {"ok": True, "product_slug": product_slug, "target_dir": str(out), "files": ["supabase_gating.sql", "gate_middleware.py"]}

TOOLS = {
    "specify_mvp": specify_mvp,
    "scaffold_gating_wrapper": scaffold_gating_wrapper,
}
