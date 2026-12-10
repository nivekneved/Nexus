"""Lightweight Python client for the aiDeven aiDeven Memory sidecar (HTTP JSON-RPC) with local SQLite fallback."""

from __future__ import annotations

import json
import os
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from typing import Any

import httpx

DEFAULT_DB = Path(__file__).resolve().parent.parent.parent / "data" / "aideven_memory.db"


class MemoryClient:
    def __init__(self, mcp_url: str | None = None, token: str | None = None, fallback_db: Path = DEFAULT_DB) -> None:
        self.mcp_url = (mcp_url or os.getenv("RUFLO_MCP_URL", "http://127.0.0.1:3100")).rstrip("/")
        self.token = token or os.getenv("RUFLO_MCP_HTTP_TOKEN", "")
        self.fallback_db = fallback_db
        self._init_sqlite()

    def _init_sqlite(self) -> None:
        self.fallback_db.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(str(self.fallback_db))) as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS memories (key TEXT PRIMARY KEY, namespace TEXT, value TEXT, updated_at REAL)"
            )
            conn.commit()

    def _headers(self) -> dict[str, str]:
        h = {"Content-Type": "application/json"}
        if self.token:
            h["Authorization"] = f"Bearer {self.token}"
        return h

    def store(self, key: str, value: str, namespace: str = "executive") -> dict[str, Any]:
        try:
            r = httpx.post(
                f"{self.mcp_url}/mcp",
                headers=self._headers(),
                json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "memory_store", "arguments": {"key": key, "value": value, "namespace": namespace}}},
                timeout=3.0,
            )
            if r.status_code == 200:
                return {"ok": True, "backend": "aideven_memory_mcp", "response": r.json()}
        except Exception:
            pass
        with closing(sqlite3.connect(str(self.fallback_db))) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO memories(key, namespace, value, updated_at) VALUES (?,?,?,?)",
                (key, namespace, value, time.time()),
            )
            conn.commit()
        return {"ok": True, "backend": "sqlite_fallback", "key": key, "namespace": namespace}

    def search(self, query: str, namespace: str = "executive", limit: int = 5) -> dict[str, Any]:
        try:
            r = httpx.post(
                f"{self.mcp_url}/mcp",
                headers=self._headers(),
                json={"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "memory_search", "arguments": {"query": query, "namespace": namespace, "limit": limit}}},
                timeout=3.0,
            )
            if r.status_code == 200:
                return {"ok": True, "backend": "aideven_memory_mcp", "response": r.json()}
        except Exception:
            pass
        with closing(sqlite3.connect(str(self.fallback_db))) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT key, namespace, value, updated_at FROM memories WHERE namespace=? AND (key LIKE ? OR value LIKE ?) ORDER BY updated_at DESC LIMIT ?",
                (namespace, f"%{query}%", f"%{query}%", limit),
            ).fetchall()
        return {"ok": True, "backend": "sqlite_fallback", "results": [dict(x) for x in rows]}
