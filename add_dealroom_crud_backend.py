with open('nexus/server.py', 'r', encoding='utf-8') as f:
    c = f.read()

dealroom_backend_code = '''
class DealRoomOfferReq(BaseModel):
    id: int = 0
    asset_name: str
    client_name: str = "Enterprise Client"
    vertical: str = "travel_dmc"
    setup_fee_mur: int = 85000
    retainer_mur: int = 25000
    buyout_mur: int = 2500000
    pitch_en: str = ""
    pitch_fr: str = ""
    demo_script: str = ""


def _init_dealroom_db():
    import sqlite3
    from contextlib import closing
    db_path = ROOT_DIR / "nexus" / "data" / "deal_room.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(str(db_path))) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS deal_room_offers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_name TEXT NOT NULL,
                client_name TEXT NOT NULL DEFAULT 'Enterprise Client',
                vertical TEXT NOT NULL DEFAULT 'travel_dmc',
                setup_fee_mur INTEGER NOT NULL DEFAULT 85000,
                retainer_mur INTEGER NOT NULL DEFAULT 25000,
                buyout_mur INTEGER NOT NULL DEFAULT 2500000,
                pitch_en TEXT NOT NULL DEFAULT '',
                pitch_fr TEXT NOT NULL DEFAULT '',
                demo_script TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )
        conn.commit()
    return db_path


@app.get("/api/dealroom/list")
def list_deal_room_offers() -> dict[str, Any]:
    """Fetch all saved Commercial Deal Room offers."""
    import sqlite3
    from contextlib import closing
    db_path = _init_dealroom_db()
    with closing(sqlite3.connect(str(db_path))) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM deal_room_offers ORDER BY id DESC;").fetchall()
    return {"ok": True, "count": len(rows), "offers": [dict(r) for r in rows]}


@app.post("/api/dealroom/save")
def save_deal_room_offer(req: DealRoomOfferReq) -> dict[str, Any]:
    """Create or update a Commercial Deal Room offer record."""
    import sqlite3
    from contextlib import closing
    db_path = _init_dealroom_db()
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")

    # Generate default EN/FR pitches if blank
    pitch_en = req.pitch_en.strip()
    pitch_fr = req.pitch_fr.strip()
    demo = req.demo_script.strip()

    if not pitch_en or not pitch_fr:
        generated = run_tool("ip_packager", "generate_deal_room", asset_name=req.asset_name, vertical=req.vertical)["result"]
        pitch_en = pitch_en or generated.get("proposal_en", f"14-Day Turnkey Deployment for {req.client_name}")
        pitch_fr = pitch_fr or generated.get("proposal_fr", f"Déploiement Clé en Main sous 14 jours pour {req.client_name}")
        demo = demo or generated.get("demo_script", "")

    with closing(sqlite3.connect(str(db_path))) as conn:
        if req.id > 0:
            conn.execute(
                """
                UPDATE deal_room_offers SET
                    asset_name = ?, client_name = ?, vertical = ?,
                    setup_fee_mur = ?, retainer_mur = ?, buyout_mur = ?,
                    pitch_en = ?, pitch_fr = ?, demo_script = ?, updated_at = ?
                WHERE id = ?;
                """,
                (req.asset_name, req.client_name, req.vertical, req.setup_fee_mur, req.retainer_mur, req.buyout_mur, pitch_en, pitch_fr, demo, now_str, req.id),
            )
            offer_id = req.id
        else:
            cur = conn.execute(
                """
                INSERT INTO deal_room_offers (asset_name, client_name, vertical, setup_fee_mur, retainer_mur, buyout_mur, pitch_en, pitch_fr, demo_script, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (req.asset_name, req.client_name, req.vertical, req.setup_fee_mur, req.retainer_mur, req.buyout_mur, pitch_en, pitch_fr, demo, now_str, now_str),
            )
            offer_id = cur.lastrowid
        conn.commit()

    return {"ok": True, "id": offer_id, "asset_name": req.asset_name, "client_name": req.client_name}


@app.delete("/api/dealroom/{offer_id}")
def delete_deal_room_offer(offer_id: int) -> dict[str, Any]:
    """Delete a Commercial Deal Room offer by ID."""
    import sqlite3
    from contextlib import closing
    db_path = _init_dealroom_db()
    with closing(sqlite3.connect(str(db_path))) as conn:
        conn.execute("DELETE FROM deal_room_offers WHERE id = ?;", (int(offer_id),))
        conn.commit()
    return {"ok": True, "id": offer_id, "deleted": True}
'''

if "list_deal_room_offers" not in c:
    pos = c.find('@app.get("/api/clients/list")')
    if pos != -1:
        c = c[:pos] + dealroom_backend_code + "\n\n" + c[pos:]

with open('nexus/server.py', 'w', encoding='utf-8') as f:
    f.write(c)

print("Added Deal Room CRUD backend endpoints to server.py successfully!")
