"""Unit tests for upgraded bandwidth_guardian product uptime & offline monitoring."""

from __future__ import annotations

from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from skills.bandwidth_guardian.tools import get_offline_products, monitor_products_uptime


class TestBandwidthGuardianUptime(unittest.TestCase):
    def test_monitor_products_uptime_detects_missing_local_asset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test_uptime.db"
            with closing(sqlite3.connect(str(db_path))) as conn:
                conn.execute(
                    "CREATE TABLE client_sites (id INTEGER PRIMARY KEY, slug TEXT, name TEXT, domain TEXT, url TEXT, health_url TEXT, status TEXT, pause_reason TEXT, last_http_status INTEGER, last_error TEXT, last_checked_at TEXT)"
                )
                conn.execute(
                    "CREATE TABLE products_catalog (id INTEGER PRIMARY KEY, name TEXT, category TEXT, url TEXT)"
                )
                conn.execute(
                    "CREATE TABLE site_incidents (id INTEGER PRIMARY KEY AUTOINCREMENT, site_slug TEXT, severity TEXT, summary TEXT, details TEXT, action_taken TEXT, detected_at TEXT, resolved_at TEXT)"
                )
                conn.execute(
                    "INSERT INTO products_catalog (id, name, category, url) VALUES (1, 'Missing Asset', 'Ebook', '/output/products/does_not_exist_12345.html')"
                )
                conn.commit()

            res = monitor_products_uptime(db_path=str(db_path))
            self.assertTrue(res["ok"])
            self.assertFalse(res["all_online"])
            self.assertEqual(res["total_checked"], 1)
            self.assertEqual(res["offline_count"], 1)
            self.assertEqual(res["offline_products"][0]["name"], "Missing Asset")

            off = get_offline_products(db_path=str(db_path))
            self.assertTrue(off["ok"])
            self.assertEqual(len(off["recent_incidents"]), 1)
            self.assertIn("Missing Asset", off["recent_incidents"][0]["summary"])
            self.assertTrue(res["whatsapp_alert"]["ok"])

    def test_uptime_signal_endpoint(self) -> None:
        from fastapi.testclient import TestClient
        from nexus.server import app

        client = TestClient(app)
        resp = client.get("/api/sites/uptime-signal")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["ok"])
        self.assertIn("all_online", data)
        self.assertIn("offline_count", data)


if __name__ == "__main__":
    unittest.main()
