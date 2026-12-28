"""FastAPI router for safe_contacts archive CRUD, categories, filtering, and pagination."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from nexus.data import safe_contacts_repo

router = APIRouter(prefix="/api/safe-contacts", tags=["safe-contacts"])


class SafeContactPayload(BaseModel):
    id: int = 0
    first_name: str = ""
    last_name: str = ""
    email: str = ""
    alt_emails: str = ""
    phone: str = ""
    alt_phones: str = ""
    gender: str = ""
    birth_date: str = ""
    locale: str = ""
    contact_group: str = "personal_email"
    source: str = "manual_ui"
    mx_status: str = ""
    contact_type: str = "personal"


class SafeContactDeleteReq(BaseModel):
    ids: list[int] = Field(default_factory=list)


class SafeContactMoveReq(BaseModel):
    ids: list[int] = Field(default_factory=list)
    target: str = "entities"


@router.get("/facets")
def api_safe_contacts_facets() -> dict[str, Any]:
    return {"ok": True, **safe_contacts_repo.get_facets()}


@router.get("/list")
def api_safe_contacts_list(
    q: str = "",
    contact_group: str = "",
    source: str = "",
    mx_status: str = "",
    domain: str = "",
    has_phone: str = "",
    has_name: str = "",
    has_email: str = "",
    sort_by: str = "id",
    sort_dir: str = "desc",
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any]:
    total, rows = safe_contacts_repo.list_contacts(
        q=q,
        contact_group=contact_group,
        source=source,
        mx_status=mx_status,
        domain=domain,
        has_phone=has_phone,
        has_name=has_name,
        has_email=has_email,
        sort_by=sort_by,
        sort_dir=sort_dir,
        limit=limit,
        offset=offset,
    )
    return {"ok": True, "total": total, "count": len(rows), "offset": offset, "limit": limit, "contacts": rows}


@router.get("/{contact_id}")
def api_safe_contact_get(contact_id: int) -> dict[str, Any]:
    row = safe_contacts_repo.get_contact(contact_id)
    if not row:
        raise HTTPException(status_code=404, detail="Contact not found")
    return {"ok": True, "contact": row}


@router.post("/create")
def api_safe_contact_create(req: SafeContactPayload) -> dict[str, Any]:
    if not req.email.strip() and not req.phone.strip():
        raise HTTPException(status_code=400, detail="Email or Phone is required.")
    try:
        new_id = safe_contacts_repo.create_contact(req.model_dump())
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="That email already exists in safe_contacts.")
    return {"ok": True, "id": new_id}


@router.post("/update")
def api_safe_contact_update(req: SafeContactPayload) -> dict[str, Any]:
    if req.id <= 0:
        raise HTTPException(status_code=400, detail="Valid contact id is required.")
    if not req.email.strip() and not req.phone.strip():
        raise HTTPException(status_code=400, detail="Email or Phone is required.")
    try:
        updated = safe_contacts_repo.update_contact(req.id, req.model_dump())
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="That email already exists in another contact.")
    if updated == 0:
        raise HTTPException(status_code=404, detail="Contact not found")
    return {"ok": True, "id": req.id}


@router.post("/delete")
def api_safe_contact_delete(req: SafeContactDeleteReq) -> dict[str, Any]:
    deleted = safe_contacts_repo.delete_contacts(req.ids)
    return {"ok": True, "deleted_count": deleted}


@router.post("/move")
def api_safe_contact_move(req: SafeContactMoveReq) -> dict[str, Any]:
    if req.target not in ("entities", "international_entities"):
        raise HTTPException(status_code=400, detail="Target must be 'entities' or 'international_entities'.")
    if not req.ids:
        return {"ok": True, "moved": 0, "inserted": 0, "merged": 0}
    res = safe_contacts_repo.move_contacts_to_b2b(req.ids, req.target)
    return {"ok": True, "target": req.target, **res}
