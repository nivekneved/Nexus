# Skill 4: `bandwidth_guardian` — Product Uptime & Offline Monitor

Monitors all live products and client platforms (`products_catalog` + `client_sites` in `local_ai/mau.db`) and logs alerts into `site_incidents` whenever any product goes offline or returns an HTTP error. Also retains capacity/leverage checks for backward compatibility.

## Tools
- `monitor_products_uptime(timeout_sec=6)` — Probes every product URL and local asset in `mau.db`, reporting `offline_products` and logging critical alerts.
- `get_offline_products()` — Returns currently degraded/paused sites and recent offline alerts from `mau.db`.
- `check_commitments(...)`, `check_time_block(...)`, `weekly_leverage_audit(...)` — Capacity and leverage checks.
