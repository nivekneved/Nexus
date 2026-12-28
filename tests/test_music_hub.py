import sys
from pathlib import Path
import unittest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient
from nexus.server import app


class TestMusicHub(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_music_catalog_returns_8_releases_and_royalties(self):
        r = self.client.get("/api/addons/music_hub/catalog")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertTrue(d["ok"])
        self.assertGreaterEqual(d["count"], 8)
        self.assertGreaterEqual(d["royalties"]["total_earnings_usd"], 0.0)

    def test_music_crud_save_and_delete(self):
        r = self.client.post(
            "/api/addons/music_hub/save",
            json={"id": "tmp_test_track_zz", "title": "Tmp Test Track", "artist": "The Hypercubes", "price_mur": 46},
        )
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])
        d_res = self.client.delete("/api/addons/music_hub/tmp_test_track_zz")
        self.assertEqual(d_res.status_code, 200)
        self.assertTrue(d_res.json()["ok"])

    def test_music_ui_elements_present(self):
        html = self.client.get("/").text
        self.assertIn('id="musicAddCard"', html)
        self.assertIn('id="musicLiveBanner"', html)
        self.assertIn('id="cdBabyReleasesTable"', html)


if __name__ == "__main__":
    unittest.main()
