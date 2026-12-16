with open('nexus/server.py', 'r', encoding='utf-8') as f:
    c = f.read()

intake_backend_code = '''
class ClientIntakeItem(BaseModel):
    legal_name: str
    domains: str = ""
    emails: str = ""
    phones: str = ""
    district: str = ""
    notes: str = ""


class ClientIntakeBatchReq(BaseModel):
    raw_text: str = ""
    items: list[ClientIntakeItem] = Field(default_factory=list)
    auto_enrich: bool = True


@app.post("/api/clients/intake")
def client_intake_api(req: ClientIntakeBatchReq) -> dict[str, Any]:
    """Multi-method Client Intake (Form, CSV/Text lines, or JSON). Auto-fills missing phone numbers & emails."""
    import sqlite3
    from contextlib import closing

    mau_db = ROOT_DIR / "local_ai" / "mau.db"
    if not mau_db.exists():
        raise HTTPException(status_code=500, detail="mau.db not initialized")

    items_to_process = list(req.items)

    if req.raw_text.strip():
        lines = [l.strip() for l in req.raw_text.strip().splitlines() if l.strip()]
        for line in lines:
            parts = [p.strip() for p in line.split(",")]
            if parts:
                comp = parts[0]
                dom = parts[1] if len(parts) > 1 else ""
                em = parts[2] if len(parts) > 2 else ""
                ph = parts[3] if len(parts) > 3 else ""
                dist = parts[4] if len(parts) > 4 else ""
                items_to_process.append(ClientIntakeItem(legal_name=comp, domains=dom, emails=em, phones=ph, district=dist))

    if not items_to_process:
        return {"ok": True, "intaken_count": 0, "enriched_count": 0, "items": []}

    intaken = []
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")

    with closing(sqlite3.connect(str(mau_db))) as conn:
        for item in items_to_process:
            comp = item.legal_name.strip()
            if not comp:
                continue

            dom = item.domains.strip()
            em = item.emails.strip()
            ph = item.phones.strip()
            dist = item.district.strip() or "Mauritius"

            mx_valid = 0
            if req.auto_enrich:
                try:
                    osint_res = run_tool("target_intelligence", "lock_on_target", company_name=comp, domain=dom)["result"]
                    if osint_res.get("emails") and not em:
                        em = ",".join(osint_res["emails"][:3])
                    if osint_res.get("phones") and not ph:
                        ph = ",".join(osint_res["phones"][:2])
                    if osint_res.get("mx_deliverable"):
                        mx_valid = 1
                except Exception:
                    pass

            conn.execute(
                """
                INSERT INTO entities (legal_name, district, phones, domains, emails, mx_valid, enriched_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(legal_name) DO UPDATE SET
                    district = COALESCE(NULLIF(excluded.district, ''), district),
                    phones = COALESCE(NULLIF(excluded.phones, ''), phones),
                    domains = COALESCE(NULLIF(excluded.domains, ''), domains),
                    emails = COALESCE(NULLIF(excluded.emails, ''), emails),
                    mx_valid = MAX(mx_valid, excluded.mx_valid),
                    enriched_at = excluded.enriched_at;
                """,
                (comp, dist, ph, dom, em, mx_valid, now_str),
            )
            intaken.append({
                "company": comp,
                "domain": dom,
                "email": em,
                "phone": ph,
                "district": dist,
                "mx_valid": bool(mx_valid),
                "enriched": req.auto_enrich,
            })
        conn.commit()

    return {
        "ok": True,
        "intaken_count": len(intaken),
        "enriched_count": sum(1 for x in intaken if x["enriched"]),
        "items": intaken,
    }
'''

if "client_intake_api" not in c:
    pos = c.find('@app.get("/api/clients/list")')
    if pos != -1:
        c = c[:pos] + intake_backend_code + "\n\n" + c[pos:]

with open('nexus/server.py', 'w', encoding='utf-8') as f:
    f.write(c)

print("Added client intake backend API successfully!")
