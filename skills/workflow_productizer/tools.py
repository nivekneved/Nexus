"""Skill 3: workflow_productizer — Blueprint Scaffolder, Cloud-Only iOS EAS Helper, ROI Sales Translator."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def scaffold_blueprint(blueprint_type: str, target_dir: str, client_slug: str = "acme") -> dict[str, Any]:
    """Generate a turnkey starter kit: 'whatsapp_webhook', 'booking_iframe_wrapper', or 'triage_portal'."""
    valid = {"whatsapp_webhook", "booking_iframe_wrapper", "triage_portal"}
    if blueprint_type not in valid:
        raise ValueError(f"Unsupported blueprint_type '{blueprint_type}'. Choose from {sorted(valid)}")

    out = Path(target_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    files_written: list[str] = []

    tenant_cfg = {
        "tenant_id": client_slug,
        "blueprint": blueprint_type,
        "brand_name": client_slug.replace("_", " ").title(),
        "currency": "MUR",
        "locales": ["en", "fr"],
    }
    (out / "tenant.config.json").write_text(json.dumps(tenant_cfg, indent=2), encoding="utf-8")
    files_written.append("tenant.config.json")

    if blueprint_type == "whatsapp_webhook":
        (out / "main.py").write_text(
            '"""Turnkey WhatsApp Booking/Notification Webhook (FastAPI -> Render/Vercel)."""\n'
            "import hashlib, hmac, os\n"
            "from fastapi import FastAPI, Header, HTTPException, Request\n"
            "app = FastAPI(title='WhatsApp Automation Webhook')\n"
            "VERIFY_TOKEN = os.getenv('WHATSAPP_VERIFY_TOKEN', '')\n"
            "APP_SECRET = os.getenv('WHATSAPP_APP_SECRET', '')\n\n"
            "@app.get('/webhook')\n"
            "def verify(hub_mode: str = '', hub_verify_token: str = '', hub_challenge: str = ''):\n"
            "    if VERIFY_TOKEN and hub_verify_token == VERIFY_TOKEN:\n"
            "        return int(hub_challenge) if hub_challenge.isdigit() else hub_challenge\n"
            "    raise HTTPException(status_code=403, detail='Verification failed')\n\n"
            "@app.post('/webhook')\n"
            "async def receive(request: Request, x_hub_signature_256: str = Header(default='')):\n"
            "    body = await request.body()\n"
            "    if APP_SECRET:\n"
            "        expected = 'sha256=' + hmac.new(APP_SECRET.encode(), body, hashlib.sha256).hexdigest()\n"
            "        if not hmac.compare_digest(expected, x_hub_signature_256):\n"
            "            raise HTTPException(status_code=401, detail='Invalid signature')\n"
            "    return {'ok': True, 'received_bytes': len(body)}\n",
            encoding="utf-8",
        )
        (out / ".env.example").write_text("WHATSAPP_VERIFY_TOKEN=\nWHATSAPP_APP_SECRET=\nSUPABASE_URL=\nSUPABASE_KEY=\n", encoding="utf-8")
        files_written += ["main.py", ".env.example"]

    elif blueprint_type == "booking_iframe_wrapper":
        (out / "index.html").write_text(
            "<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{tenant_cfg['brand_name']} — Booking Portal</title>"
            "<style>body{margin:0;font-family:system-ui,sans-serif;background:#0b1220;color:#fff}header{padding:14px 20px;border-bottom:1px solid #1e293b}iframe{width:100%;height:calc(100vh - 56px);border:0}</style>"
            f"</head><body><header><strong>{tenant_cfg['brand_name']}</strong> — Instant Online Booking</header>"
            "<iframe id='ibe' src='ABOUT:BLANK' title='Booking Engine' loading='lazy'></iframe>"
            "<script>fetch('./tenant.config.json').then(r=>r.json()).then(c=>{if(c.booking_iframe_url)document.getElementById('ibe').src=c.booking_iframe_url;});</script>"
            "</body></html>\n",
            encoding="utf-8",
        )
        files_written.append("index.html")

    else:  # triage_portal
        (out / "schema.sql").write_text(
            "-- Supabase RLS-Ready Triage Portal Schema (Mauritius DPA 2017 compliant)\n"
            "create table if not exists triage_intakes (\n"
            "  id uuid primary key default gen_random_uuid(),\n"
            "  tenant_id text not null,\n"
            "  encrypted_payload text not null,\n"
            "  urgency text check (urgency in ('low','medium','high','critical')) default 'low',\n"
            "  created_at timestamptz default now()\n"
            ");\n"
            "alter table triage_intakes enable row level security;\n",
            encoding="utf-8",
        )
        (out / ".env.example").write_text("SUPABASE_URL=\nSUPABASE_ANON_KEY=\nCLIENT_ENCRYPTION_SALT=\n", encoding="utf-8")
        files_written += ["schema.sql", ".env.example"]

    return {"ok": True, "blueprint": blueprint_type, "target_dir": str(out), "files_written": files_written}


def generate_cloud_ios_eas_plan(app_name: str, bundle_id: str) -> dict[str, Any]:
    """Generate a Windows-11 / No-Mac Expo EAS cloud build config and App Store Connect release checklist."""
    eas_json = {
        "cli": {"version": ">= 12.0.0"},
        "build": {
            "preview": {"distribution": "internal", "ios": {"simulator": False}},
            "production": {"autoIncrement": True, "ios": {"resourceClass": "m-medium"}},
        },
        "submit": {
            "production": {
                "ios": {
                    "ascAppId": "SET_APP_STORE_CONNECT_APP_ID",
                    "appleTeamId": "SET_APPLE_TEAM_ID",
                }
            }
        },
    }
    checklist = [
        "1. Run from Windows 11 PowerShell: `npx eas-cli login` (no local Mac or Xcode required).",
        f"2. Verify `app.json` has `ios.bundleIdentifier = '{bundle_id}'` and updated version/buildNumber.",
        "3. Cloud build: `npx eas-cli build --platform ios --profile production` (builds on Expo macOS cloud).",
        "4. Auto-submit to TestFlight: `npx eas-cli submit --platform ios --latest`.",
        "5. Open App Store Connect in Chrome on Windows 11 -> assign TestFlight group -> Submit for Review.",
    ]
    return {"app_name": app_name, "bundle_id": bundle_id, "eas_json": eas_json, "windows_cloud_checklist": checklist}


def translate_to_roi_copy(technical_feature: str, target_industry: str = "travel_agency", language: str = "both") -> dict[str, Any]:
    """Rewrite a technical capability into outcome-focused executive sales copy (EN/FR)."""
    en = (
        f"For {target_industry.replace('_', ' ').title()} Leaders: Instead of buying '{technical_feature}', "
        f"you eliminate manual follow-ups, capture 100% of after-hours inquiries automatically, "
        f"and save 12–18 staff hours every week — deployed in 14 days for a fixed price."
    )
    fr = (
        f"Pour les dirigeants ({target_industry.replace('_', ' ')}) : Au lieu d'acheter « {technical_feature} », "
        f"vous supprimez les relances manuelles, captez 100 % des demandes hors horaires et économisez "
        f"12 à 18 heures d'équipe par semaine — déployé en 14 jours à prix fixe."
    )
    out: dict[str, Any] = {"technical_input": technical_feature, "target_industry": target_industry}
    if language in ("en", "both"):
        out["roi_copy_en"] = en
    if language in ("fr", "both"):
        out["roi_copy_fr"] = fr
    return out


TOOLS = {
    "scaffold_blueprint": scaffold_blueprint,
    "generate_cloud_ios_eas_plan": generate_cloud_ios_eas_plan,
    "translate_to_roi_copy": translate_to_roi_copy,
}
