"""
Role-Based Access Dependency (#10)
----------------------------------
Lightweight role hierarchy (`readonly` < `staff` < `owner`) for FastAPI routes.
In production (`AIDEVEN_ENV=production`), defaults fail-closed to `readonly`
unless `AIDEVEN_ROLE` or a validated `X-AiDeven-Role` header grants more.
"""
from __future__ import annotations

import os
from fastapi import HTTPException, Request

ROLE_RANK: dict[str, int] = {
    "readonly": 1,
    "staff": 2,
    "owner": 3,
}


def resolve_request_role(request: Request | None = None) -> str:
    """Resolve effective role for the current request (fail-closed in production)."""
    is_prod = os.getenv("AIDEVEN_ENV", "").strip().lower() == "production"
    default_role = "readonly" if is_prod else "owner"
    env_role = (os.getenv("AIDEVEN_ROLE") or default_role).strip().lower()
    if request is not None:
        hdr = (request.headers.get("x-aideven-role") or "").strip().lower()
        if hdr in ROLE_RANK and not is_prod:
            return hdr
    return env_role if env_role in ROLE_RANK else "readonly"


def require_role(min_role: str):
    """FastAPI dependency enforcing at least `min_role` (`readonly` | `staff` | `owner`)."""
    required_rank = ROLE_RANK.get(min_role, ROLE_RANK["owner"])

    def _check(request: Request) -> str:
        actual = resolve_request_role(request)
        if ROLE_RANK.get(actual, 0) < required_rank:
            raise HTTPException(
                status_code=403,
                detail=f"Insufficient role '{actual}' (requires '{min_role}').",
            )
        return actual

    return _check
