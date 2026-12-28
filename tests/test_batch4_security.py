from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from nexus.core.rbac import require_role
from nexus.core.usb_crypto import decrypt_usb_bundle, export_encrypted_usb_bundle


class TestBatch4Security(unittest.TestCase):
    def test_encrypted_usb_bundle_round_trip_and_wrong_passphrase(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            db = t / "mau.db"
            with closing(sqlite3.connect(str(db))) as conn:
                conn.execute("CREATE TABLE entities (id INTEGER PRIMARY KEY, name TEXT)")
                conn.execute("INSERT INTO entities VALUES (1, 'Secret Co')")
                conn.commit()
            cfg = t / "tenant_config.json"
            cfg.write_text('{"ok": true}', encoding="utf-8")
            bundle = t / "usb.aidev.enc"

            enc = export_encrypted_usb_bundle("StrongPass123!", bundle, db_path=db, include_files=[cfg])
            self.assertTrue(enc["ok"])
            self.assertIn("mau.db", enc["files"])
            self.assertIn("tenant_config.json", enc["files"])

            bad = decrypt_usb_bundle(bundle, "WrongPass999!", t / "out_bad")
            self.assertFalse(bad["ok"])

            good = decrypt_usb_bundle(bundle, "StrongPass123!", t / "out_good")
            self.assertTrue(good["ok"])
            self.assertTrue((t / "out_good" / "mau.db").is_file())
            self.assertTrue((t / "out_good" / "tenant_config.json").is_file())

    def test_require_role_hierarchy(self) -> None:
        app = FastAPI()

        @app.get("/owner")
        def owner_route(role: str = Depends(require_role("owner"))):
            return {"role": role}

        @app.get("/read")
        def read_route(role: str = Depends(require_role("readonly"))):
            return {"role": role}

        c = TestClient(app)
        self.assertEqual(c.get("/owner", headers={"X-AiDeven-Role": "readonly"}).status_code, 403)
        self.assertEqual(c.get("/read", headers={"X-AiDeven-Role": "readonly"}).status_code, 200)
        self.assertEqual(c.get("/owner", headers={"X-AiDeven-Role": "owner"}).status_code, 200)


if __name__ == "__main__":
    unittest.main()
