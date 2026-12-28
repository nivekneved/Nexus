"""
First-Run System Preflight Checker (read-only, zero secrets exposed).
Checks Python, OS RAM, disk space, DB location (OneDrive risk), DB integrity,
installed software inventory (all / partial / missing), Ollama reachability,
and minimum required settings.
"""
from __future__ import annotations

from contextlib import closing
import ctypes
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from typing import Any

from nexus.core.db_path import ROOT_DIR, get_mau_db_path
from nexus.core.env_settings import read_env_map
from nexus.core.http_pool import http_get
from nexus.core.tenant_config import load_tenant_config

GUIDES_PATH = ROOT_DIR / "nexus" / "static" / "data" / "onboarding_guides.json"

_CLOUD_AI_KEYS = (
    "GEMINI_API_KEY",
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "XAI_API_KEY",
    "DEEPSEEK_API_KEY",
    "MISTRAL_API_KEY",
    "OPENROUTER_API_KEY",
    "OLLAMA_API_KEY",
)


def _get_ram_gb() -> float | None:
    if os.name != "nt":
        return None
    try:
        class _MemStatus(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        st = _MemStatus()
        st.dwLength = ctypes.sizeof(_MemStatus)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
        return round(st.ullTotalPhys / (1024 ** 3), 1)
    except Exception:
        return None


def _probe_cli_version(binary: str, args: tuple[str, ...] = ("--version",)) -> tuple[bool, str, str]:
    """Return (installed, path, version_line) with a strict 3s timeout."""
    found = shutil.which(binary)
    if not found:
        return False, "", ""
    try:
        proc = subprocess.run(
            [found, *args],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        out = (proc.stdout or proc.stderr or "").strip().splitlines()
        return True, found, (out[0].strip()[:60] if out else "installed")
    except Exception:
        return True, found, "installed"


def detect_installed_software() -> dict[str, Any]:
    """Inventory installed prerequisite software so setup skips what already exists."""
    sw_guides = (_load_guides().get("software") or {})
    py_ok = False
    py_path = ""
    py_ver = ""
    py_launcher = shutil.which("py")
    if py_launcher:
        ok312, p312, v312 = _probe_cli_version("py", ("-3.12", "--version"))
        if ok312 and "3.12" in v312:
            py_ok, py_path, py_ver = True, p312, v312
    if not py_ok:
        found_py, p_py, v_py = _probe_cli_version("python", ("--version",))
        if found_py and "3.12" in v_py:
            py_ok, py_path, py_ver = True, p_py, v_py
        elif found_py:
            py_path, py_ver = p_py, f"{v_py} (requires 3.12)"

    items: list[dict[str, Any]] = [
        {
            "id": "python",
            "label": "Python 3.12",
            "required": True,
            "installed": py_ok,
            "version": py_ver,
            "path": py_path,
            "action": "skip" if py_ok else "install_required",
            "url": "" if py_ok else (sw_guides.get("python_312") or {}).get("url", ""),
        }
    ]
    specs = (
        ("ollama", "Ollama (Local AI)", "ollama", ("--version",), False, (sw_guides.get("ollama") or {}).get("url", "")),
        ("node", "Node.js (WhatsApp Bridge)", "node", ("--version",), False, (sw_guides.get("nodejs") or {}).get("url", "")),
        ("git", "Git (Updates)", "git", ("--version",), False, "https://git-scm.com/download/win"),
        ("docker", "Docker (Optional)", "docker", ("--version",), False, "https://www.docker.com/products/docker-desktop/"),
    )
    for key, label, binary, args, required, url in specs:
        ok, path, ver = _probe_cli_version(binary, args)
        items.append({
            "id": key,
            "label": label,
            "required": required,
            "installed": ok,
            "version": ver,
            "path": path,
            "action": "skip" if ok else ("install_required" if required else "install_optional"),
            "url": "" if ok else url,
        })
    installed_count = sum(1 for i in items if i["installed"])
    missing_required = [i["id"] for i in items if i["required"] and not i["installed"]]
    state = "all_installed" if installed_count == len(items) else ("partial" if installed_count > 0 else "none")
    return {
        "state": state,
        "installed_count": installed_count,
        "total": len(items),
        "missing_required": missing_required,
        "items": items,
    }


def _check_ollama(base_url: str) -> tuple[bool, str]:
    target = (base_url or "http://127.0.0.1:11434").rstrip("/") + "/api/tags"
    try:
        r = http_get(target, timeout=1.5)
        if 200 <= r.status_code < 300:
            models = [m.get("name") for m in (r.json().get("models") or []) if isinstance(m, dict)]
            return True, f"Online ({len(models)} model(s): {', '.join(models[:3])})" if models else "Online (0 models pulled)"
        return False, f"HTTP {r.status_code}"
    except Exception:
        return False, "Not running or unreachable"


def _load_guides() -> dict[str, Any]:
    if not GUIDES_PATH.is_file():
        return {"software": {}, "keys": {}}
    try:
        return json.loads(GUIDES_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {"software": {}, "keys": {}}


def _chk(cid: str, label: str, status: str, detail: str, url: str = "") -> dict[str, Any]:
    return {"id": cid, "label": label, "status": status, "detail": detail, "url": url}


def _check_database() -> dict[str, Any]:
    db = get_mau_db_path()
    if "onedrive" in str(db).lower():
        return _chk("database", "SQLite Database", "warn", f"Inside OneDrive (WAL conflict risk): {db}")
    if not db.is_file():
        return _chk("database", "SQLite Database", "missing", "Missing")
    try:
        with closing(sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True, timeout=3.0)) as conn:
            ic = conn.execute("PRAGMA integrity_check").fetchone()[0]
        return _chk("database", "SQLite Database", "pass" if ic == "ok" else "missing", f"OK · {db}" if ic == "ok" else f"Integrity: {ic}")
    except Exception as exc:
        return _chk("database", "SQLite Database", "missing", f"Read error: {str(exc)[:80]}")


def run_preflight_checks() -> dict[str, Any]:
    """Return structured PASS/WARN/MISSING checklist, software inventory, and guides."""
    guides = _load_guides()
    sw, keys = guides.get("software") or {}, guides.get("keys") or {}
    env, tenant = read_env_map(), load_tenant_config()
    brand, settlement = tenant.get("brand") or {}, tenant.get("settlement") or {}

    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    disk_gb = round(shutil.disk_usage(str(ROOT_DIR)).free / (1024 ** 3), 1)
    ram_gb = _get_ram_gb()
    ollama_ok, ollama_detail = _check_ollama(env.get("OLLAMA_BASE_URL") or os.getenv("OLLAMA_BASE_URL") or "http://127.0.0.1:11434")
    has_cloud = any((env.get(k) or os.getenv(k) or "").strip() for k in _CLOUD_AI_KEYS)
    node_bin = shutil.which("node")
    has_brand = bool(str(brand.get("operator_name") or "").strip() and str(settlement.get("account_number") or "").strip())

    checks = [
        _chk("python", f"Python ({py_ver})", "pass" if sys.version_info[:2] == (3, 12) else "warn", "Python 3.12 matched." if sys.version_info[:2] == (3, 12) else "Python 3.12 recommended for bundled wheels.", (sw.get("python_312") or {}).get("url", "")),
        _chk("disk", f"Disk Space ({disk_gb} GB free)", "pass" if disk_gb >= 5.0 else "warn", "Sufficient disk space." if disk_gb >= 5.0 else "Free at least 5 GB before pulling local AI models."),
        *([_chk("ram", f"System RAM ({ram_gb} GB)", "pass" if ram_gb >= 8.0 else "warn", "Ready for local Ollama (3B-7B)." if ram_gb >= 8.0 else "Use a Cloud AI key instead of large local Ollama models.")] if ram_gb is not None else []),
        _check_database(),
        _chk("ollama", "Ollama (Local AI)", "pass" if ollama_ok else ("warn" if has_cloud else "missing"), ollama_detail, (sw.get("ollama") or {}).get("url", "")),
        _chk("ai_ready", "AI Provider Ready", "pass" if (ollama_ok or has_cloud) else "missing", "At least one local or cloud AI provider is available." if (ollama_ok or has_cloud) else "Start Ollama or paste 1 Cloud AI key below (Gemini recommended).", (keys.get("GEMINI_API_KEY") or {}).get("url", "")),
        _chk("nodejs", "Node.js (Optional · WhatsApp)", "pass" if node_bin else "warn", f"Found: {node_bin}" if node_bin else "Optional — install only if using WhatsApp bridge.", (sw.get("nodejs") or {}).get("url", "")),
        _chk("tenant", "Brand & Settlement Config", "pass" if has_brand else "missing", "Configured." if has_brand else "Fill Operator Name & Primary Bank Account in the White-Label section below."),
    ]
    return {
        "ok": True,
        "summary": {"total": len(checks), "passed": sum(c["status"] == "pass" for c in checks), "missing": sum(c["status"] == "missing" for c in checks)},
        "software_inventory": detect_installed_software(),
        "checks": checks,
        "guides": guides,
    }
