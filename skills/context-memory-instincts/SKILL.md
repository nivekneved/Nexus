---
name: context-memory-instincts
description: Permanent operational instincts & non-negotiable engineering rules to prevent repeat mistakes.
---

# aiDeven Operational Lessons & Non-Negotiable Instincts Note

> **Document Ref:** LESSONS-INSTINCTS-2026
> **Target System:** aiDeven Autonomous Enterprise Operating System
> **Date Recorded:** 2026-12-20 21:08:37 MUT
> **Mandate:** Permanent engineering instincts to prevent repeating operational or code mistakes.

---

## 🛡️ Non-Negotiable Engineering Rules & Anti-Regression Instincts

### Rule 01: Telemetry Hygiene & Server-Side Caching
- **Mistake Avoided:** Uncached 10-second polling of external client domains (`travellounge.mu`, `med360.mu`), causing log noise and 308 redirect overhead.
- **Instinct Rule:** NEVER poll external APIs or ping client domains on high-frequency UI timers without a **minimum 60–120 second server-side cache**. Always use canonical URLs (`https://www.med360.mu/`) to eliminate 308/301 redirects.

### Rule 02: Python Dictionary Declaration Position
- **Mistake Avoided:** Placing `TOOLS = {...}` dictionary at line 139 in `skills/financial_invoice_pack/tools.py` before `def create_financial_document` was defined at line 150, causing `NameError`.
- **Instinct Rule:** In Python modules, function definitions (`def fn()`) MUST be declared **BEFORE** referencing them in module-level dictionaries (`TOOLS = {...}`). Always place `TOOLS` dictionaries at the very bottom of the tool module file.

### Rule 03: JavaScript vs. Python String Method Discipline
- **Mistake Avoided:** Calling `.strip()` on a JavaScript string in `nexus/static/js/app.js`, throwing `TypeError: ...strip is not a function` and breaking the client directory rendering.
- **Instinct Rule:** JavaScript strings use `.trim()`, NOT `.strip()`. Never mix Python string methods into client-side JavaScript code.

### Rule 04: Stage Isolation & Clean Dashboard Standards
- **Mistake Avoided:** Rendering large workbench forms on Stage 1 (`Executive Overview`) when they belong in dedicated workspace pages.
- **Instinct Rule:** Stage 1 (`Executive Overview`) MUST remain an ultra-clean, high-level summary dashboard. Forms belong ONLY in their dedicated standalone workspace stages (`Stage 10` for Quotes, `Stage 11` for Invoices, `Stage 12` for Payment Settlement, `Stage 13` for Opportunity Scorer, `Stage 14` for Overdue Chaser).

### Rule 05: Complete Stage Range Iteration in SPA Navigation
- **Mistake Avoided:** `showStage(num, btn)` iterating `for (let i = 1; i <= 9; i++)`, causing Stage 10, 11, 12, etc. to render a blank black page.
- **Instinct Rule:** In `showStage(num, btn)`, ALWAYS iterate through the complete stage count (`for (let i = 1; i <= 21; i++)`) and wrap stage callbacks in safe `try/catch` blocks so higher stages never render blank.

---

*Certified & Logged as Permanent System Instincts by Lead Engineer.*


### Rule 06: Zero-Typing Policy & Mandatory 1-Click Presets
- **Mistake Avoided:** Leaving blank date inputs (`dd/mm/yyyy`) or empty form fields requiring manual typing, frustrating the operator in 2026.
- **Instinct Rule:** ALL date inputs MUST auto-default to valid future dates on page load (+14 days for quotes/invoices). ALL form fields MUST provide 1-click preset chips/buttons (`⚡ +14 Days`, `⚡ +30 Days`, `+ Retainer Rs 4,200`) so forms can be submitted in **1 click with ZERO manual typing**.

### Rule 07: Elite Cinematic Content Standard (No Mediocrity)
- **Mistake Avoided:** Generating generic, amateur TikTok scripts for @kevinadlib or using basic sales copy that fails to convert.
- **Instinct Rule:** Karuna Deven Pawaray operates at an executive, 20+ year architectural level. ALL marketing, TikTok scripts, and emails must reflect this. Use Socratic, authoritative hooks. Direct cinematic camera angles (high contrast, moody). Zero fluff, zero generic emojis. Challenge the audience's assumptions immediately.
