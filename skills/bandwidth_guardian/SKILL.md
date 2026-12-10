# Skill 4: `bandwidth_guardian` — Schedule, Energy & Commitment Protection

Enforces Deven's non-negotiable boundaries: **max 3 active clients**, **max 15 hours/week active oversight**, protected **meditation & family time**, and a **Weekly Leverage Audit**.

## Tools
1. `check_commitments(proposed_client="", proposed_weekly_hours=0.0)` — Reads `copilot/commitments.json` and enforces the 3-client / 15-hour hard cap, returning a clear `ALLOW` or `HARD_STOP` decision.
2. `check_time_block(time_hhmm="")` — Checks whether a proposed meeting/task falls inside the 09:30–12:30 Executive Batching Window or violates a protected meditation/family block.
3. `weekly_leverage_audit(tasks_json="[]")` — Categorizes weekly tasks into **High Leverage (IP / Strategy / Sales)** vs **Low Leverage (Manual Debugging / Admin)** and recommends what to automate, delegate, or drop.
