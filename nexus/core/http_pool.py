"""
Shared HTTP Connection Pool for aiDeven Nexus
---------------------------------------------
Provides a single thread-safe `httpx.Client` pool with keep-alive connections
so backend routes, providers, and skills avoid opening a new TCP+TLS socket
on every outbound request.
"""
from __future__ import annotations

import atexit
import threading
from typing import Any

import httpx

_POOL_LOCK = threading.Lock()
_SHARED_CLIENT: httpx.Client | None = None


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
    """Perform a pooled HTTP GET request."""
    return get_http_client().get(url, **kwargs)


def http_post(url: str, **kwargs: Any) -> httpx.Response:
    """Perform a pooled HTTP POST request."""
    return get_http_client().post(url, **kwargs)


def http_head(url: str, **kwargs: Any) -> httpx.Response:
    """Perform a pooled HTTP HEAD request."""
    return get_http_client().head(url, **kwargs)


def close_http_client() -> None:
    """Close the shared `httpx.Client` pool cleanly on shutdown."""
    global _SHARED_CLIENT
    with _POOL_LOCK:
        if _SHARED_CLIENT is not None and not _SHARED_CLIENT.is_closed:
            _SHARED_CLIENT.close()
        _SHARED_CLIENT = None


atexit.register(close_http_client)
