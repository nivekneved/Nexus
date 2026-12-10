# aiDeven — Unified Sovereign AI Executive Co-Pilot & Platform

**aiDeven** consolidates the verified working features from `Agents` (Nexus), `Mau-ai`, `Artex` (clean-room defensive core in Python), and `ruflo` (minimal AgentDB/MCP memory sidecar) with a dedicated **8-Skill Personal AI Executive Co-Pilot** built for **Karuna Deven Pawaray** (Mauritius, EN/FR, Windows 11 native).

## What's Inside
- **`GEMINI_SYSTEM_PROMPT.md`** — Master Chief-of-Staff system prompt (paste into Gemini Gems or used automatically by `copilot/`).
- **`copilot/`** — Dual-runtime Executive Co-Pilot (`google-genai` Gemini Pro + local `Ollama`), CLI, `commitments.json` (3-client / 15h cap), and `tenant.config.example.json`.
- **`skills/`** — 8 modular, locally executable skills:
  1. `ip_packager` — Repo architecture extractor, white-label sanitizer, EN/FR Deal Room (MUR/USD/EUR)
  2. `advisory_engine` — Anti-coding gatekeeper, EN/FR Fractional CTO SOW, Vendor/PR risk auditor (DPA 2017/GDPR)
  3. `workflow_productizer` — WhatsApp/booking/triage scaffolders, Cloud-Only iOS EAS build helper, ROI translator
  4. `bandwidth_guardian` — 3-client/15h cap tracker, sacred daily time-block enforcer, weekly leverage audit
  5. `rapid_cashflow_hunter` — EN/FR 4-sentence warm outreach, 48h IT Audit packager, 14-day white-label pitch
  6. `local_quant_lab` — Local `yfinance`/`pandas`/`ta` screener, rule-based backtester, 1–2% risk/stop-loss guardrail (non-custodial)
  7. `micro_saas_factory` — Pain-point -> 1-day MVP coding-agent spec, Vercel+Supabase payment/API-key gating wrapper
  8. `digital_ip_monetizer` — Framework -> executive playbook generator, 90-min Executive Clarity funnel + intake
- **`nexus/`** — Cleaned Nexus FastAPI server (16 verified working agents, real IMAP/SMTP/WhatsApp/PayPal/Base L2, zero mocks or evasion modules) + **`nexus/core/artex_guard/`** (clean-room Python implementation of Artex's defensive patterns: `llmpool`, `guard`/HITL approvals, `notify`, `egress`, token budgets & prompt-injection framing, `llmrec`).
- **`local_ai/`** — Full Mau-AI local sovereign engine (Ollama SSE, `mau.db` with 36,524 Mauritian companies + FTS5, `/ingest` drop-folder watcher, local voice).
- **`services/memory_mcp/`** — Minimal ruflo copy (AgentDB SQLite/RVF vector memory + MCP server + `.harness/mcp-policy.json`).

## Quick Start (Windows 11)
```powershell
# 1. Configure environment
copy .env.example .env

# 2. Install Python dependencies (recommended inside a venv)
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 3. Test any of the 8 Executive Co-Pilot skills immediately via CLI
.\.venv\Scripts\python.exe copilot\cli.py list
.\.venv\Scripts\python.exe copilot\cli.py run bandwidth_guardian check_commitments
.\.venv\Scripts\python.exe copilot\cli.py run advisory_engine filter_request --request "Fix CSS padding on login form"

# 4. Launch the unified web server (Co-Pilot + Nexus Platform + Local-AI on port 8000)
.\start.bat
```
