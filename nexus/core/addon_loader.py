"""
Pluggable Addon Loader for aiDeven Nexus
--------------------------------------
Discovers self-contained addons under `aiCodes/addons/<addon_id>/addon.json`,
mounts enabled FastAPI APIRouters automatically, and exposes addon metadata
and tools without modifying core `server.py` or `app.js`.
"""
from __future__ import annotations

import importlib.util
import json
import threading
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
ADDONS_DIR = ROOT_DIR / "addons"

_REQUIRED_KEYS = ("id", "name", "version")
_ENABLED_LOCK = threading.Lock()
_ENABLED_CACHE: dict[str, bool] = {}


def _load_module_from_path(mod_name: str, file_path: Path):
    """Dynamically import a Python module from a file path inside addons/."""
    spec = importlib.util.spec_from_file_location(mod_name, str(file_path))
    if not spec or not spec.loader:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _parse_addon_manifest(addon_dir: Path) -> dict[str, Any] | None:
    """Read and validate one `addon.json` manifest."""
    manifest_path = addon_dir / "addon.json"
    if not manifest_path.is_file():
        return None
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(data, dict) or any(not data.get(k) for k in _REQUIRED_KEYS):
        return None
    return {
        "id": str(data["id"]),
        "name": str(data["name"]),
        "version": str(data["version"]),
        "category": str(data.get("category") or "General"),
        "description": str(data.get("description") or ""),
        "enabled": bool(data.get("enabled", True)),
        "icon": str(data.get("icon") or "🧩"),
        "menu_group": str(data.get("menu_group") or "grp-connect"),
        "workspace_id": str(data.get("workspace_id") or ""),
        "workspaces": list(data.get("workspaces") or ([data["workspace_id"]] if data.get("workspace_id") else [])),
        "router_file": str(data.get("router_file") or "router.py"),
        "tools_file": str(data.get("tools_file") or "tools.py"),
        "ui_html_file": str(data.get("ui_html_file") or "ui.html"),
        "ui_js_file": str(data.get("ui_js_file") or "ui.js"),
        "help_file": str(data.get("help_file") or "help.json"),
        "schema_file": str(data.get("schema_file") or "schema.sql"),
        "path": str(addon_dir),
    }


def discover_addons() -> list[dict[str, Any]]:
    """Return all valid addon manifests discovered under `aiCodes/addons/`."""
    if not ADDONS_DIR.exists():
        return []
    addons: list[dict[str, Any]] = []
    for child in sorted(ADDONS_DIR.iterdir()):
        if not child.is_dir() or child.name.startswith(("_", ".")):
            continue
        meta = _parse_addon_manifest(child)
        if meta:
            addons.append(meta)
    return addons


def is_addon_enabled(addon_id: str) -> bool:
    """Return cached runtime enabled state for an addon (updated on toggle)."""
    with _ENABLED_LOCK:
        if addon_id in _ENABLED_CACHE:
            return _ENABLED_CACHE[addon_id]
    for addon in discover_addons():
        if addon["id"] == addon_id:
            with _ENABLED_LOCK:
                _ENABLED_CACHE[addon_id] = bool(addon["enabled"])
            return bool(addon["enabled"])
    return False


def _make_addon_enabled_guard(addon_id: str):
    """FastAPI dependency that blocks requests immediately when an addon is disabled."""
    def _guard() -> None:
        if not is_addon_enabled(addon_id):
            raise HTTPException(
                status_code=503,
                detail=f"Addon '{addon_id}' is currently disabled.",
            )
    return _guard


def mount_addons(app: FastAPI) -> list[str]:
    """Mount FastAPI `router` objects from all enabled addons onto `app` with live enable guard."""
    mounted: list[str] = []
    for addon in discover_addons():
        with _ENABLED_LOCK:
            _ENABLED_CACHE[addon["id"]] = bool(addon["enabled"])
        if not addon["enabled"]:
            continue
        router_path = Path(addon["path"]) / addon["router_file"]
        if not router_path.is_file():
            continue
        mod = _load_module_from_path(f"addons.{addon['id']}.router", router_path)
        router = getattr(mod, "router", None) if mod else None
        if router is not None:
            app.include_router(router, dependencies=[Depends(_make_addon_enabled_guard(addon["id"]))])
            mounted.append(addon["id"])
    return mounted


def get_addon_tools() -> dict[str, dict[str, Any]]:
    """Collect `TOOLS = {...}` dictionaries from all enabled addons."""
    collected: dict[str, dict[str, Any]] = {}
    for addon in discover_addons():
        if not addon["enabled"]:
            continue
        tools_path = Path(addon["path"]) / addon["tools_file"]
        if not tools_path.is_file():
            continue
        mod = _load_module_from_path(f"addons.{addon['id']}.tools", tools_path)
        tools_dict = getattr(mod, "TOOLS", None) if mod else None
        if isinstance(tools_dict, dict):
            collected[addon["id"]] = tools_dict
    return collected


def set_addon_enabled(addon_id: str, enabled: bool) -> dict[str, Any]:
    """Enable or disable an addon by updating its `addon.json` manifest."""
    for addon in discover_addons():
        if addon["id"] == addon_id:
            manifest_path = Path(addon["path"]) / "addon.json"
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            data["enabled"] = bool(enabled)
            manifest_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            with _ENABLED_LOCK:
                _ENABLED_CACHE[addon_id] = bool(enabled)
            return {"ok": True, "id": addon_id, "enabled": bool(enabled)}
    return {"ok": False, "error": f"Addon '{addon_id}' not found"}


def render_enabled_addon_html() -> str:
    """Concatenate `ui.html` sections from all enabled addons."""
    chunks: list[str] = []
    for addon in discover_addons():
        if not addon["enabled"]:
            continue
        html_path = Path(addon["path"]) / addon["ui_html_file"]
        if html_path.is_file():
            chunks.append(html_path.read_text(encoding="utf-8"))
    return "\n".join(chunks)


def render_enabled_addon_scripts(cache_bust: str = "20261228a") -> str:
    """Emit `<script>` tags for every enabled addon providing a `ui.js` file."""
    tags: list[str] = []
    for addon in discover_addons():
        if not addon["enabled"]:
            continue
        js_path = Path(addon["path"]) / addon["ui_js_file"]
        if js_path.is_file():
            tags.append(f'<script src="/api/addons/{addon["id"]}/ui.js?v={cache_bust}"></script>')
    return "\n  ".join(tags)


def get_addon_ui_js(addon_id: str) -> str | None:
    """Return `ui.js` text for an enabled addon, or None if missing/disabled."""
    for addon in discover_addons():
        if addon["id"] == addon_id and addon["enabled"]:
            js_path = Path(addon["path"]) / addon["ui_js_file"]
            if js_path.is_file():
                return js_path.read_text(encoding="utf-8")
    return None


def get_addon_help_entries() -> dict[str, Any]:
    """Merge `help.json` dictionaries from all enabled addons."""
    merged: dict[str, Any] = {}
    for addon in discover_addons():
        if not addon["enabled"]:
            continue
        help_path = Path(addon["path"]) / addon["help_file"]
        if not help_path.is_file():
            continue
        try:
            data = json.loads(help_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                merged.update(data)
        except Exception:
            continue
    return merged


def run_addon_schemas(db_path: Path | None = None) -> list[str]:
    """Execute idempotent `schema.sql` files for enabled addons against mau.db."""
    from contextlib import closing
    import sqlite3
    from nexus.core.db_path import get_mau_db_path

    target = db_path or get_mau_db_path()
    applied: list[str] = []
    for addon in discover_addons():
        if not addon["enabled"]:
            continue
        schema_path = Path(addon["path"]) / addon["schema_file"]
        if not schema_path.is_file():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(str(target), timeout=15.0)) as conn:
            conn.executescript(schema_path.read_text(encoding="utf-8"))
            conn.commit()
        applied.append(addon["id"])
    return applied
