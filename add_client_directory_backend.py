import re

with open('nexus/server.py', 'r', encoding='utf-8') as f:
    c = f.read()

backend_code = """
class ClientUpdateReq(BaseModel):
    id: int
    legal_name: str = ""
    district: str = ""
    phones: str = ""
    emails: str = ""
    domains: str = ""
    whatsapp: str = ""


class OsintBatchReq(BaseModel):
    company_ids: list[int] = Field(default_factory=list)
    run_all: bool = False


@app.get("/api/clients/list")
def list_clients_directory(
    q: str = "",
    district: str = "",
    sort_by: str = "legal_name",
    order: str = "asc",
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    """Fetch all client entities from mau.db with sorting, district filtering, and OSINT status."""
    import sqlite3
    from contextlib import closing

    mau_db = ROOT_DIR / "local_ai" / "mau.db"
    if not mau_db.exists():
        return {"ok": True, "count": 0, "total": 0, "clients": []}

    q_clean = q.strip()
    dist_clean = district.strip()
    lim = max(1, min(int(limit), 200))
    off = max(0, int(offset))
    ord_dir = "DESC" if order.lower() == "desc" else "ASC"

    allowed_sorts = {"legal_name": "legal_name", "district": "district", "enriched_at": "enriched_at", "id": "id"}
    sort_col = allowed_sorts.get(sort_by, "legal_name")

    where_clauses = []
    params = []

    if q_clean:
        where_clauses.append("(legal_name LIKE ? OR domains LIKE ? OR emails LIKE ? OR brn LIKE ?)")
        params.extend([f"%{q_clean}%", f"%{q_clean}%", f"%{q_clean}%", f"%{q_clean}%"])
    if dist_clean:
        where_clauses.append("district LIKE ?")
        params.append(f"%{dist_clean}%")

    where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

    with closing(sqlite3.connect(str(mau_db))) as conn:
        conn.row_factory = sqlite3.Row
        total = conn.execute(f"SELECT count(*) FROM entities {where_sql};", params).fetchone()[0]

        query = f"SELECT * FROM entities {where_sql} ORDER BY {sort_col} {ord_dir} LIMIT ? OFFSET ?;"
        rows = conn.execute(query, params + [lim, off]).fetchall()

    clients = []
    for r in rows:
        d = dict(r)
        d["company_name"] = d.get("legal_name", "")
        d["primary_domain"] = (d.get("domains") or "").split(",")[0].strip()
        d["primary_email"] = (d.get("emails") or "").split(",")[0].strip()
        clients.append(d)

    return {"ok": True, "total": total, "count": len(clients), "limit": lim, "offset": off, "clients": clients}


@app.post("/api/clients/update")
def update_client_record(req: ClientUpdateReq) -> dict[str, Any]:
    """Edit and update a client's detail sheet record in mau.db."""
    import sqlite3
    from contextlib import closing

    mau_db = ROOT_DIR / "local_ai" / "mau.db"
    if not mau_db.exists():
        raise HTTPException(status_code=404, detail="mau.db database not found")

    with closing(sqlite3.connect(str(mau_db))) as conn:
        conn.execute(
            """
            UPDATE entities SET
                legal_name = COALESCE(NULLIF(?, ''), legal_name),
                district = COALESCE(NULLIF(?, ''), district),
                phones = COALESCE(NULLIF(?, ''), phones),
                emails = COALESCE(NULLIF(?, ''), emails),
                domains = COALESCE(NULLIF(?, ''), domains),
                whatsapp = COALESCE(NULLIF(?, ''), whatsapp),
                enriched_at = ?
            WHERE id = ?;
            """,
            (
                req.legal_name.strip(),
                req.district.strip(),
                req.phones.strip(),
                req.emails.strip(),
                req.domains.strip(),
                req.whatsapp.strip(),
                time.strftime("%Y-%m-%d %H:%M:%S"),
                int(req.id),
            ),
        )
        conn.commit()

    return {"ok": True, "id": req.id, "updated": True}


@app.post("/api/clients/osint-batch")
def launch_osint_batch(req: OsintBatchReq) -> dict[str, Any]:
    """Launch deep OSINT enrichment on selected or all client records."""
    import sqlite3
    from contextlib import closing

    mau_db = ROOT_DIR / "local_ai" / "mau.db"
    if not mau_db.exists():
        return {"ok": False, "error": "mau.db not found"}

    ids = req.company_ids
    with closing(sqlite3.connect(str(mau_db))) as conn:
        conn.row_factory = sqlite3.Row
        if req.run_all:
            rows = conn.execute("SELECT id, legal_name, domains FROM entities WHERE domains IS NOT NULL AND length(domains) > 3 LIMIT 20;").fetchall()
        elif ids:
            placeholders = ",".join("?" for _ in ids)
            rows = conn.execute(f"SELECT id, legal_name, domains FROM entities WHERE id IN ({placeholders});", ids).fetchall()
        else:
            return {"ok": True, "processed": 0, "results": []}

    results = []
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")

    for r in rows:
        cid = r["id"]
        comp = r["legal_name"]
        dom = (r["domains"] or "").split(",")[0].strip()

        # Run OSINT Lock-On
        res = run_tool("target_intelligence", "lock_on_target", company_name=comp, domain=dom)["result"]
        found_emails = res.get("emails", [])
        found_phones = res.get("phones", [])
        mx_valid = 1 if res.get("mx_deliverable") else 0

        # Update mau.db entity record
        with closing(sqlite3.connect(str(mau_db))) as conn:
            conn.execute(
                """
                UPDATE entities SET
                    emails = COALESCE(NULLIF(?, ''), emails),
                    phones = COALESCE(NULLIF(?, ''), phones),
                    mx_valid = ?,
                    enriched_at = ?
                WHERE id = ?;
                """,
                (",".join(found_emails[:5]), ",".join(found_phones[:3]), mx_valid, now_str, cid),
            )
            conn.commit()

        results.append({
            "id": cid,
            "company": comp,
            "domain": dom,
            "emails_found": len(found_emails),
            "mx_valid": bool(mx_valid),
            "sales_angle": res.get("recommended_sales_angle", ""),
        })

    return {"ok": True, "processed": len(results), "results": results}
"""

if "list_clients_directory" not in c:
    pos = c.find("@app.get(\"/api/deals/prospects\")")
    if pos != -1:
        c = c[:pos] + backend_code + "\n\n" + c[pos:]

with open('nexus/server.py', 'w', encoding='utf-8') as f:
    f.write(c)

print("Added Client Directory & OSINT Batch endpoints to nexus/server.py successfully!")
