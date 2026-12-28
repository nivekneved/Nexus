# aiDeven Pluggable Addons

Drop any new self-contained feature into `aiCodes/addons/<addon_id>/` with:
1. `addon.json` — manifest (`id`, `name`, `version`, `category`, `enabled`, `router_file`, `tools_file`, `workspace_id`, `menu_group`)
2. `router.py` — optional FastAPI `router = APIRouter(prefix="/api/addons/<addon_id>")` (auto-mounted at startup)
3. `tools.py` — optional `TOOLS = {...}` callable dictionary (auto-discovered via `get_addon_tools()`)

No edits to `nexus/server.py` are required when adding new backend addons.
