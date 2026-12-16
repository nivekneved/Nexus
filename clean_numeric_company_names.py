import re
import sqlite3
from pathlib import Path

db_path = Path('./local_ai/mau.db')
if db_path.exists():
    with sqlite3.connect(str(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT id, legal_name, domains, emails FROM entities;").fetchall()

        fixed_count = 0
        for r in rows:
            name = str(r["legal_name"] or "").strip()
            dom = str(r["domains"] or "").strip()
            em = str(r["emails"] or "").strip()

            # If name is purely numeric (e.g. 10007806)
            if re.match(r"^\d+$", name):
                clean_name = ""
                if "aepatel" in dom or "aepatel" in em:
                    clean_name = "A. E. Patel & Co. Ltd."
                elif dom:
                    clean_name = dom.split(".")[0].replace("-", " ").title() + " Ltd"
                elif em and "@" in em:
                    clean_name = em.split("@")[1].split(".")[0].replace("-", " ").title() + " Ltd"
                else:
                    clean_name = f"Enterprise Client #{r['id']}"

                conn.execute("UPDATE entities SET legal_name = ? WHERE id = ?;", (clean_name, r["id"]))
                fixed_count += 1
                print(f"Fixed ID #{r['id']}: '{name}' -> '{clean_name}'")

        conn.commit()
        print(f"Cleaned {fixed_count} numeric company names in mau.db!")
