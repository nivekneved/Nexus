import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient
from nexus.core import product_live_sync
from nexus.server import app


class TestProductLiveSync(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_diagnose_single_product_returns_health_grade(self):
        with patch.object(product_live_sync, "_probe_single_site", return_value={"ok": True, "http_status": 200, "latency_ms": 120, "error": ""}), \
             patch.object(product_live_sync, "_check_ssl_expiry", return_value={"ok": True, "days_left": 60, "error": ""}), \
             patch.object(product_live_sync, "_probe_dns_records", return_value=(["mx.zoho.com"], "", "v=spf1 ~all", "v=DMARC1; p=none")):
            r = self.client.post("/api/chief/products/travellounge/diagnose")
            self.assertEqual(r.status_code, 200)
            d = r.json()
            self.assertTrue(d["ok"])
            self.assertEqual(d["health_score"], 100)
            self.assertEqual(d["grade"], "GOOD")


if __name__ == "__main__":
    unittest.main()
