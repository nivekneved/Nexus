"""Shared domain, environment, and utility helpers consolidated across aiDeven."""

from __future__ import annotations
import logging

import os
from pathlib import Path
import re

DEFAULT_ENV_PATH = Path(__file__).resolve().parent.parent.parent / ".env"


def clean_domain(
    raw: str,
    *,
    strip_www: bool = False,
    blocked_domains: frozenset[str] = frozenset(),
) -> str:
    """Normalize a raw domain/URL string into a lowercase host, or '' if invalid/blocked."""
    d = (raw or "").split(",")[0].strip()
    d = re.sub(r"^https?://", "", d).split("/")[0].split("?")[0].strip().lower()
    if strip_www and d.startswith("www."):
        d = d[4:]
    if blocked_domains and (not d or "." not in d or d in blocked_domains or "mcci-member" in d):
        return ""
    return d


def read_env_var(name: str, default: str = "", env_path: Path | None = None) -> str:
    """Read an environment variable from os.environ or fallback .env file."""
    val = os.environ.get(name, "").strip()
    if val:
        return val
    target = env_path or DEFAULT_ENV_PATH
    if target.exists():
        try:
            for line in target.read_text(encoding="utf-8", errors="ignore").splitlines():
                m = re.match(rf"^{re.escape(name)}\s*=\s*(.*)$", line.strip())
                if m:
                    raw = m.group(1).strip()
                    if (raw.startswith('"') and raw.endswith('"')) or (raw.startswith("'") and raw.endswith("'")):
                        raw = raw[1:-1]
                    return raw.strip()
        except OSError as _exc:
            logging.getLogger(__name__).debug("%s", _exc)
    return default


def creator_override_enabled(env_path: Path | None = None) -> bool:
    """Return True when AIDEVEN_CREATOR_OVERRIDE is enabled."""
    return read_env_var("AIDEVEN_CREATOR_OVERRIDE", "false", env_path=env_path).lower() in {"1", "true", "yes"}
