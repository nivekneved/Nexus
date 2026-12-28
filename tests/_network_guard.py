"""Offline network guard for unit tests (#13). Blocks real external HTTP calls."""
from __future__ import annotations

from contextlib import contextmanager
import os
from typing import Iterator


@contextmanager
def mock_network_guard() -> Iterator[None]:
    """Force AIDEVEN_SOVEREIGN_LOCAL_ONLY=true inside a test block to block non-loopback HTTP."""
    prev = os.environ.get("AIDEVEN_SOVEREIGN_LOCAL_ONLY")
    os.environ["AIDEVEN_SOVEREIGN_LOCAL_ONLY"] = "true"
    try:
        yield
    finally:
        if prev is None:
            os.environ.pop("AIDEVEN_SOVEREIGN_LOCAL_ONLY", None)
        else:
            os.environ["AIDEVEN_SOVEREIGN_LOCAL_ONLY"] = prev
