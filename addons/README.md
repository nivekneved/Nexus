# aiDeven Pluggable Addons

Drop any self-contained vertical module into `aiCodes/addons/<addon_id>/` with:
1. `addon.json` — manifest (`id`, `name`, `version`, `category`, `enabled`, `router_file`, `tools_file`, `ui_html_file`, `ui_js_file`, `help_file`, `schema_file`, `workspace_id`, `menu_group`)
2. `router.py` — optional FastAPI `router` (auto-mounted at startup when enabled)
3. `tools.py` — optional `TOOLS = {...}` callable dictionary (auto-discovered via `get_addon_tools()`)
4. `ui.html` — optional `<section id="ws-...">` markup (auto-injected into `index.html` at `<!-- ADDONS:UI_HTML -->`)
5. `ui.js` — optional frontend script (auto-served at `/api/addons/<addon_id>/ui.js` and injected at `<!-- ADDONS:UI_JS -->`)
6. `help.json` — optional page-help entries (auto-merged at `GET /api/addons/help`)
7. `schema.sql` — optional idempotent `CREATE TABLE IF NOT EXISTS` statements (auto-run at startup when enabled)

No edits to `nexus/server.py`, `nexus/static/index.html`, or `nexus/static/data/ui_help.json` are required when adding, disabling, or removing addons.
