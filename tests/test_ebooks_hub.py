import sys
from pathlib import Path
import unittest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient
from nexus.server import app


class TestEbooksHub(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_ebooks_catalog_returns_real_ebooks_and_pdfs(self):
        r = self.client.get("/api/addons/ebooks_hub/catalog")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertTrue(d["ok"])
        self.assertGreaterEqual(d["count"], 5)
        ids = {e["id"] for e in d["ebooks"]}
        self.assertIn("human_operating_manual", ids)
        self.assertIn("baking_cup_cheat_sheet", ids)
        self.assertGreaterEqual(d["pdf_ready_count"], 4)

    def test_ebooks_funnel_endpoint(self):
        r = self.client.post(
            "/api/addons/ebooks_hub/funnel",
            json={"ebook_title": "The Human Operating Manual", "price_usd": 15.0},
        )
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertTrue(d["ok"])
        self.assertEqual(len(d["email_funnel_5day"]), 3)
        self.assertIn("Pamela Pawaray", d["mcb_settlement"])
        self.assertNotIn("000443260370", str(d))

    def test_ebooks_storefront_ui_elements_present(self):
        html = self.client.get("/").text
        self.assertIn('id="ebooksCatalogTable"', html)
        self.assertIn('id="ebookFunnelOutputCard"', html)
        self.assertIn('id="ebookLiveBanner"', html)

    def test_ebooks_crud_create_and_delete(self):
        r = self.client.post(
            "/api/addons/ebooks_hub/create",
            json={"id": "tmp_test_ebook_zz", "title": "Tmp Test Ebook", "price_mur": 500},
        )
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])
        d_res = self.client.delete("/api/addons/ebooks_hub/tmp_test_ebook_zz")
        self.assertEqual(d_res.status_code, 200)
        self.assertTrue(d_res.json()["ok"])


if __name__ == "__main__":
    unittest.main()
