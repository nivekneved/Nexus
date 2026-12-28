import sqlite3
import sys
import tempfile
from pathlib import Path
import unittest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient
from nexus.core.dpa_sanitizer import create_dpa_clean_handover_db
from nexus.server import app


class TestBuyerReadiness(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_tenant_config_endpoint(self):
        r = self.client.get("/api/tenant/config")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertTrue(d["ok"])
        self.assertIn("issuers", d["config"])
        self.assertIn("settlement", d["config"])
        self.assertEqual(d["config"]["settlement"]["swift"], "MCBLMUMU")

    def test_dpa_clean_handover_purges_personal_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = create_dpa_clean_handover_db(output_dir=tmp)
            self.assertTrue(res["ok"])
            clean_db = Path(res["clean_db_path"])
            self.assertTrue(clean_db.exists())
            conn = sqlite3.connect(str(clean_db))
            wa_cnt = conn.execute("SELECT COUNT(*) FROM whatsapp_messages").fetchone()[0]
            prod_cnt = conn.execute("SELECT COUNT(*) FROM products_catalog").fetchone()[0]
            conn.close()
            self.assertEqual(wa_cnt, 0)
            self.assertGreaterEqual(prod_cnt, 10)

    def test_sla_contracts_summary_endpoint(self):
        r = self.client.get("/api/addons/sla_contracts/summary")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertTrue(d["ok"])
        self.assertIn("effective_mrr_mur", d)


if __name__ == "__main__":
    unittest.main()
