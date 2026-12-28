"""
Turnkey WebApps & Site Monitor Addon Router.
--------------------------------------------
Mounts the `/api/sites/*` live uptime monitor, DNS/MX/SMTP diagnostics,
and signed HMAC maintenance switch routes via the pluggable addon loader.
"""
from __future__ import annotations

from nexus.api.sites import router  # noqa: F401
