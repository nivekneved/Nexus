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
from pathlib import Path
from typing import Any

from fastapi import FastAPI

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
ADDONS_DIR = ROOT_DIR / "addons"

_REQUIRED_KEYS = ("id", "name", "version")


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


def mount_addons(app: FastAPI) -> list[str]:
    """Mount FastAPI `router` objects from all enabled addons onto `app`."""
    mounted: list[str] = []
    for addon in discover_addons():
        if not addon["enabled"]:
            continue
        router_path = Path(addon["path"]) / addon["router_file"]
        if not router_path.is_file():
            continue
        mod = _load_module_from_path(f"addons.{addon['id']}.router", router_path)
        router = getattr(mod, "router", None) if mod else None
        if router is not None:
            app.include_router(router)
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
            return {"ok": True, "id": addon_id, "enabled": bool(enabled)}
    return {"ok": False, "error": f"Addon '{addon_id}' not found"}
