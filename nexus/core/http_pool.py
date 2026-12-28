"""
Shared HTTP Connection Pool for aiDeven Nexus
---------------------------------------------
Provides a single thread-safe `httpx.Client` pool with keep-alive connections
so backend routes, providers, and skills avoid opening a new TCP+TLS socket
on every outbound request.
"""
from __future__ import annotations

import atexit
import os
import threading
from typing import Any
from urllib.parse import urlparse

import httpx

_POOL_LOCK = threading.Lock()
_SHARED_CLIENT: httpx.Client | None = None
_LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1", "host.docker.internal", "testserver"}


def _enforce_local_only(url: str) -> None:
    """Block non-loopback outbound HTTP immediately (0ms) when AIDEVEN_SOVEREIGN_LOCAL_ONLY=true."""
    if os.getenv("AIDEVEN_SOVEREIGN_LOCAL_ONLY", "").strip().lower() not in ("1", "true", "yes"):
        return
    host = (urlparse(str(url)).hostname or "").strip("[]").lower()
    if host and host not in _LOOPBACK_HOSTS:
        raise httpx.ConnectError(f"Outbound request to '{host}' blocked by AIDEVEN_SOVEREIGN_LOCAL_ONLY=true")


def get_http_client() -> httpx.Client:
    """Return the process-wide shared `httpx.Client` connection pool."""
    global _SHARED_CLIENT
    with _POOL_LOCK:
        if _SHARED_CLIENT is None or _SHARED_CLIENT.is_closed:
            _SHARED_CLIENT = httpx.Client(
                timeout=10.0,
                follow_redirects=True,
                limits=httpx.Limits(max_keepalive_connections=16, max_connections=32),
            )
        return _SHARED_CLIENT


def http_get(url: str, **kwargs: Any) -> httpx.Response:
    """Perform a pooled HTTP GET request (honors AIDEVEN_SOVEREIGN_LOCAL_ONLY)."""
    _enforce_local_only(url)
    return get_http_client().get(url, **kwargs)


def http_post(url: str, **kwargs: Any) -> httpx.Response:
    """Perform a pooled HTTP POST request (honors AIDEVEN_SOVEREIGN_LOCAL_ONLY)."""
    _enforce_local_only(url)
    return get_http_client().post(url, **kwargs)


def http_head(url: str, **kwargs: Any) -> httpx.Response:
    """Perform a pooled HTTP HEAD request (honors AIDEVEN_SOVEREIGN_LOCAL_ONLY)."""
    _enforce_local_only(url)
    return get_http_client().head(url, **kwargs)


def close_http_client() -> None:
    """Close the shared `httpx.Client` pool cleanly on shutdown."""
    global _SHARED_CLIENT
    with _POOL_LOCK:
        if _SHARED_CLIENT is not None and not _SHARED_CLIENT.is_closed:
            _SHARED_CLIENT.close()
        _SHARED_CLIENT = None


atexit.register(close_http_client)
