---
name: code_quality_guardian
description: Executable regression gate, secret/XSS leak scanner, skill/doc drift detector, and diff constraint auditor for aiDeven.
---

# Skill: `code_quality_guardian`

Brings engineering quality gates (`run_regression_gate`, `scan_secret_and_xss_leaks`, `check_doc_and_skill_drift`, `audit_diff_constraints`) directly into aiDeven's Python runtime.

## Tools
- `run_regression_gate(run_tests=True)` — Compiles all Python files under `copilot/`, `nexus/`, `skills/` and runs `unittest`.
- `scan_secret_and_xss_leaks(target_dir="")` — Scans for leaked API keys/private keys and unguarded `dangerouslySetInnerHTML`.
- `check_doc_and_skill_drift()` — Confirms all `SKILL_NAMES` in `copilot/runtime.py` export `TOOLS` and are listed in `docs/SKILLS_CHEATSHEET.md`.
- `audit_diff_constraints(target_dir="")` — Flags added `@ts-ignore`, `eslint-disable`, `# type: ignore`, or `@unittest.skip` in `git diff`.
- `audit_ui_ux_standards()` — Verifies `app.js` syntax, `.trim()` hygiene, on-demand-only polling (no background brief/inbox/harvest loops), `← Back` navigation, and DataTable/CRUD controls.
