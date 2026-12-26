"""Skill 1: ip_packager — Real local repo scanner, white-label sanitizer, and EN/FR Deal Room generator."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".next", "dist", "build", "backups", ".shadow_bak"}

HOSTING_COST_HINTS = {
    "vercel.json": ("Vercel Pro", 20),
    "render.yaml": ("Render Web Service", 19),
    "Dockerfile": ("Container Host / Fly / Render", 15),
    "supabase": ("Supabase Pro", 25),
    "eas.json": ("Expo EAS Cloud iOS/Android", 0),
}

API_PATTERNS = {
    "Supabase": r"supabase",
    "WhatsApp Business API": r"whatsapp|graph\.facebook\.com|wa\.me|open-wa",
    "Travelport / Galileo / GOL IBE": r"galileo|travelport|gol.?ibe",
    "Google Gemini": r"google\.genai|generativelanguage|GEMINI_API_KEY",
    "PayPal REST": r"paypal\.com|PAYPAL_CLIENT_ID",
    "Stripe": r"stripe",
    "Ollama Local": r"11434|ollama",
}

SECRET_REGEX = re.compile(
    r"""(?i)(api[_-]?key|secret|token|password|private[_-]?key)\s*[:=]\s*["']([A-Za-z0-9_\-./+=]{12,})["']"""
)
ENV_REF_REGEX = re.compile(r"""(?:os\.getenv|process\.env\.|os\.environ\.get)\(?["']?([A-Z][A-Z0-9_]{2,})["']?""")

def _iter_source_files(root: Path, max_files: int = 800):
    count = 0
    for p in root.rglob("*"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.is_file() and p.suffix.lower() in {".py", ".ts", ".tsx", ".js", ".jsx", ".json", ".sql", ".yaml", ".yml", ".toml", ".html", ".env", ".md"}:
            yield p
            count += 1
            if count >= max_files:
                break

def scan_repo_architecture(repo_path: str, output_path: str = "") -> dict[str, Any]:
    """Scan a target repo and produce a buyer-ready ARCHITECTURE.md with Mermaid diagram and cloud cost estimate."""
    root = Path(repo_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Repository path not found: {root}")

    stack: set[str] = set()
    hosting: list[tuple[str, int]] = []
    detected_apis: set[str] = set()
    sql_files: list[str] = []
    env_vars: set[str] = set()

    dependencies: list[str] = []

    if (root / "package.json").exists():
        pkg_text = (root / "package.json").read_text(encoding="utf-8", errors="ignore")
        if "react-native" in pkg_text or "expo" in pkg_text:
            stack.add("React Native / Expo")
        elif "next" in pkg_text:
            stack.add("Next.js")
        elif "react" in pkg_text:
            stack.add("React")
        if "typescript" in pkg_text:
            stack.add("TypeScript")

        try:
            pkg_data = json.loads(pkg_text)
            deps = {**pkg_data.get("dependencies", {}), **pkg_data.get("devDependencies", {})}
            for d in list(deps.keys())[:15]:  # Top 15 dependencies
                dependencies.append(f"{d} ({deps[d]})")
        except json.JSONDecodeError:
            pass

    if (root / "requirements.txt").exists() or (root / "pyproject.toml").exists():
        stack.add("Python")
        req = ((root / "requirements.txt").read_text(encoding="utf-8", errors="ignore") if (root / "requirements.txt").exists() else "")
        if "fastapi" in req.lower():
            stack.add("FastAPI")
    if (root / "go.mod").exists():
        stack.add("Go")

    for marker, (label, cost) in HOSTING_COST_HINTS.items():
        if (root / marker).exists():
            hosting.append((label, cost))

    for f in _iter_source_files(root):
        if f.suffix.lower() == ".sql":
            sql_files.append(str(f.relative_to(root)))
        text = f.read_text(encoding="utf-8", errors="ignore")[:20000]
        for api_name, pat in API_PATTERNS.items():
            if re.search(pat, text, re.IGNORECASE):
                detected_apis.add(api_name)
        for m in ENV_REF_REGEX.findall(text):
            env_vars.add(m)

    monthly_usd = sum(c for _, c in hosting) or 25
    stack_list = sorted(stack) or ["Custom Application"]
    api_list = sorted(detected_apis) or ["None detected"]

    mermaid_nodes = "\n".join(f"    App --> API{i}[{a}]" for i, a in enumerate(api_list))
    md = f"""# {root.name} — Buyer-Ready Architecture Overview

## 1. Tech Stack
- **Frameworks / Languages:** {", ".join(stack_list)}
- **Database / Migrations:** {len(sql_files)} SQL migration/schema file(s) ({", ".join(sql_files[:5]) or "SQLite/Managed DB"})
- **Third-Party Integrations:** {", ".join(api_list)}
{f"- **Core Dependencies:** {', '.join(dependencies)}" if dependencies else ""}

## 2. System Topology
```mermaid
flowchart LR
    User[Client / Operator] --> App[{root.name} Core]
{mermaid_nodes}
```

## 3. Hosting Footprint & Estimated Monthly Ops Cost
{chr(10).join(f"- {lbl}: ~${cost}/mo" for lbl, cost in hosting) or "- Standard Cloud Tier (Vercel + Supabase): ~$25–$45/mo"}
- **Estimated Baseline Monthly Cost:** **~${monthly_usd} USD/month**

## 4. Required Environment Variables ({len(env_vars)} detected)
```text
{chr(10).join(sorted(env_vars)[:40]) or "None detected"}
```
"""
    if output_path:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(md, encoding="utf-8")

    return {
        "repo": str(root),
        "stack": stack_list,
        "apis": api_list,
        "sql_files_count": len(sql_files),
        "estimated_monthly_usd": monthly_usd,
        "env_vars_count": len(env_vars),
        "written_to": output_path or None,
        "architecture_md": md,
    }

def sanitize_for_whitelabel(repo_path: str, client_terms: str = "travellounge,travel lounge,med360,deven") -> dict[str, Any]:
    """Scan a repo for hardcoded client branding, URLs, and potential secrets; emit .env.example and tenant.config.json."""
    root = Path(repo_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Repository path not found: {root}")

    terms = [t.strip().lower() for t in client_terms.split(",") if t.strip()]
    branding_hits: list[dict[str, Any]] = []
    secret_hits: list[dict[str, Any]] = []
    env_vars: set[str] = set()

    for f in _iter_source_files(root):
        if f.name in {".env", ".env.local"}:
            continue
        rel = str(f.relative_to(root))
        for idx, line in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), start=1):
            low = line.lower()
            for term in terms:
                if term in low and len(branding_hits) < 60:
                    branding_hits.append({"file": rel, "line": idx, "term": term})
            if SECRET_REGEX.search(line) and "example" not in low and "placeholder" not in low and len(secret_hits) < 40:
                secret_hits.append({"file": rel, "line": idx, "note": "Potential hardcoded secret (redacted)"})
            for m in ENV_REF_REGEX.findall(line):
                env_vars.add(m)

    env_example = "\n".join(f"{k}=" for k in sorted(env_vars)) + "\n"
    tenant_template = {
        "tenant_id": "new_client_slug",
        "brand_name": "CLIENT_DISPLAY_NAME",
        "domain": "app.clientdomain.mu",
        "support_email": "support@clientdomain.mu",
        "whatsapp_e164": "+23050000000",
        "currency": "MUR",
        "locales": ["en", "fr"],
        "required_env_vars": sorted(env_vars)[:40],
    }

    return {
        "repo": str(root),
        "branding_matches": len(branding_hits),
        "branding_sample": branding_hits[:20],
        "potential_secret_locations": secret_hits,
        "env_example": env_example,
        "tenant_config_template": tenant_template,
    }

def generate_deal_room(asset_name: str, vertical: str = "travel_dmc", language: str = "both") -> dict[str, Any]:
    """Generate a bilingual (EN/FR) 1-page commercial pitch, MUR/USD/EUR licensing tiers, payment rails, and demo script."""
    tiers = {
        "tier_1_saas_license": {"mur": "Rs 25,000 / month", "usd": "$550 / month", "eur": "€500 / month", "includes": "14-Day White-Label Deployment, tenant config, quarterly advisory check-in (zero custom coding)."},
        "tier_2_regional_exclusivity": {"mur": "Rs 65,000 / month", "usd": "$1,400 / month", "eur": "€1,300 / month", "includes": "Territory exclusivity (Mauritius / Indian Ocean), priority SLA, cloud EAS mobile builds."},
        "tier_3_full_ip_buyout": {"mur": "Rs 950,000 one-time", "usd": "$20,500 one-time", "eur": "€19,000 one-time", "includes": "Full source code transfer, ARCHITECTURE.md, sanitized repo, 2-hour executive handover."},
    }
    payment_rails = {
        "binance_pay_usdt": "0%-Fee Binance Pay / USDT (ID: 1281989020)",
        "paypal_card": "PayPal / Card via Beacons (https://beacons.ai/powerray)",
        "mcb_juice": "MCB Juice (+230 5816 9420)",
    }
    en_pitch = (
        f"# {asset_name} — Turnkey Commercial Asset ({vertical})\n"
        f"**Outcome:** Deploy a battle-tested production platform via 14-Day White-Label Deployment instead of spending 6–9 months and Rs 1.5M+ on agency development.\n"
        f"**Zero Lock-In:** Runs on standard cloud infrastructure (~$25–$60/mo), white-labeled via `tenant.config.json`, Mauritius DPA 2017 & GDPR ready.\n"
        f"**Flagship Executive & Strategic Tracks:**\n"
        f"- **48-Hour IT Architecture & DPA 2017 Audit** (Rs 35,000 flat fee) & **Fractional CTO Retainer** (strictly capped at 3 active clients).\n"
        f"**Payment Rails:** 0%-Fee Binance Pay / USDT (ID: `1281989020`) | PayPal / Card (`https://beacons.ai/powerray`) | MCB Juice (`+230 5816 9420`).\n"
    )
    fr_pitch = (
        f"# {asset_name} — Actif Logiciel Clé en Main ({vertical})\n"
        f"**Résultat :** Déployez une plateforme éprouvée en production en 14 jours (Déploiement Marque Blanche) au lieu de 6 à 9 mois de développement sur mesure.\n"
        f"**Souveraineté :** Hébergement cloud standard (~25–60 $/mois), marque blanche via `tenant.config.json`, conforme DPA 2017 (Maurice) & RGPD.\n"
        f"**Offres Exécutives & Stratégiques Complémentaires :**\n"
        f"- **Audit Architecture IT & DPA 2017 en 48h** (Rs 35 000 forfait) & **CTO Fractionnel** (plafonné à 3 clients actifs).\n"
        f"**Règlement Commercial :** Binance Pay / USDT sans frais 0 % (ID : `1281989020`) | PayPal / Carte (`https://beacons.ai/powerray`) | MCB Juice (`+230 5816 9420`).\n"
    )
    demo_script = [
        "00:00–02:00: Show the live customer flow (booking / triage / WhatsApp automation) — zero slides.",
        "02:00–05:00: Show `tenant.config.json` swap — prove white-label rebranding in under 5 minutes.",
        "05:00–08:00: Show monthly cloud bill (~$40/mo) vs. agency maintenance retainers.",
        "08:00–10:00: Present SaaS License vs. Full IP Buyout (MUR / USD / EUR) and instant settlement via 0%-Fee Binance Pay / USDT (1281989020), PayPal/Card, or MCB Juice.",
    ]
    out: dict[str, Any] = {
        "asset_name": asset_name,
        "vertical": vertical,
        "pricing_tiers": tiers,
        "payment_rails": payment_rails,
        "demo_walkthrough": demo_script,
    }
    if language in ("en", "both"):
        out["pitch_en"] = en_pitch
    if language in ("fr", "both"):
        out["pitch_fr"] = fr_pitch
    return out

TOOLS = {
    "scan_repo_architecture": scan_repo_architecture,
    "sanitize_for_whitelabel": sanitize_for_whitelabel,
    "generate_deal_room": generate_deal_room,
}
