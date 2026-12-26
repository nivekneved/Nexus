import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from local_ai.app import get_db
from nexus.core.db_path import get_mau_db_path
from nexus.server import app
from skills.rapid_cashflow_hunter.tools import hunt_rapid_cashflow_leads


class TestPlatformUpgrades(unittest.TestCase):
    def test_skill_detail_and_providers_apis(self) -> None:
        client = TestClient(app)
        r_sk = client.get("/api/copilot/skills/rapid_cashflow_hunter")
        self.assertEqual(r_sk.status_code, 200)
        sk = r_sk.json()["skill"]
        self.assertIn("hunt_rapid_cashflow_leads", sk["tools"])
        self.assertGreater(len(sk["doc_markdown"]), 100)

        r_prov = client.get("/api/system/providers")
        self.assertEqual(r_prov.status_code, 200)
        prov = r_prov.json()
        self.assertTrue(prov["ok"])
        self.assertIn("baileys_whatsapp", prov["messaging"])
        self.assertIn("openai", prov["llm"])
        self.assertIn("deepseek", prov["llm"])
        self.assertNotIn("sk-", r_prov.text)
        self.assertNotIn("github_pat_", r_prov.text)

    def test_products_order_and_complete_datasheets(self) -> None:
        client = TestClient(app)
        r = client.get("/api/products/list")
        self.assertEqual(r.status_code, 200)
        prods = r.json()["products"]
        self.assertGreaterEqual(len(prods), 11)
        ids = [p["id"] for p in prods]
        self.assertEqual(ids[1:4], ["travellounge", "whatsapp_flight_enquiry_booking", "med360"])
        for p in prods:
            for field in ("name", "client", "tech_stack", "domain", "pitch_en", "pitch_fr"):
                self.assertTrue(str(p.get(field) or "").strip(), f"{p['id']} missing {field}")

    def test_rapid_cashflow_leads_and_db_path_override(self) -> None:
        res = hunt_rapid_cashflow_leads(limit=3)
        self.assertTrue(res["ok"])
        for p in res["warm_b2b_prospects"]:
            self.assertNotIn("Enterprise Client #", p["legal_name"])

        with patch.dict(os.environ, {"MAU_DB_PATH": "G:/aiDeven_Sovereign_Vault/project/local_ai/mau.db"}):
            self.assertEqual(str(get_mau_db_path()).replace("\\", "/"), "G:/aiDeven_Sovereign_Vault/project/local_ai/mau.db")

        with get_db() as conn:
            self.assertEqual(conn.execute("SELECT 1").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
