"""Unit & API tests for Client Sites Monitor, HMAC Maintenance Switch, and Internal Pause Guard."""

from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
import time
import unittest

from fastapi.testclient import TestClient

from nexus.api.sites import (
    ensure_sites_schema,
    is_domain_or_email_paused,
    sign_maintenance_payload,
    verify_maintenance_signature,
)
from nexus.server import app


class TestClientSitesMonitor(unittest.TestCase):
    def test_hmac_sign_and_verify(self) -> None:
        secret = "unit-test-secret-123"
        ts = str(int(time.time()))
        body = b'{"paused":true,"reason":"outage"}'
        sig = sign_maintenance_payload(secret, ts, body)

        ok, msg = verify_maintenance_signature(secret, ts, f"sha256={sig}", body)
        self.assertTrue(ok, msg)

        bad_ok, _ = verify_maintenance_signature(secret, ts, "sha256=deadbeef", body)
        self.assertFalse(bad_ok)

        old_ts = str(int(time.time()) - 900)
        old_sig = sign_maintenance_payload(secret, old_ts, body)
        exp_ok, _ = verify_maintenance_signature(secret, old_ts, f"sha256={old_sig}", body)
        self.assertFalse(exp_ok)

    def test_schema_seed_and_domain_pause_lookup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test_sites.db"
            ensure_sites_schema(db_path)
            paused, info = is_domain_or_email_paused("booking@travellounge.mu", db_path=db_path)
            self.assertFalse(paused)
            self.assertIsNone(info)

            from contextlib import closing
            import sqlite3
            with closing(sqlite3.connect(str(db_path))) as conn:
                conn.execute("UPDATE client_sites SET status = 'paused', pause_reason = 'Maintenance' WHERE slug = 'travellounge'")
                conn.commit()

            paused, info = is_domain_or_email_paused("booking@travellounge.mu", db_path=db_path)
            self.assertTrue(paused)
            self.assertEqual(info["slug"], "travellounge")

    def test_api_endpoints_and_outreach_guard(self) -> None:
        client = TestClient(app)

        st = client.get("/api/sites/status")
        self.assertEqual(st.status_code, 200)
        data = st.json()
        self.assertTrue(data["ok"])
        slugs = {s["slug"] for s in data["sites"]}
        self.assertIn("travellounge", slugs)
        self.assertIn("med360", slugs)
        self.assertIn("ennrevennsourir", slugs)

        snip = client.get("/api/sites/travellounge/snippet")
        self.assertEqual(snip.status_code, 200)
        self.assertEqual(snip.json()["stack"], "nextjs")

        selftest = client.post("/api/sites/test-switch")
        self.assertEqual(selftest.status_code, 200)
        self.assertTrue(selftest.json()["all_passed"])

        # Test target endpoint directly with valid & invalid HMAC
        secret = os.getenv("AIDEVEN_TEST_SWITCH_SECRET", "aideven-local-test-secret")
        ts = str(int(time.time()))
        payload = json.dumps({"paused": True, "reason": "API test"}, separators=(",", ":")).encode("utf-8")
        sig = sign_maintenance_payload(secret, ts, payload)
        ok_resp = client.post(
            "/api/sites/test-switch/target",
            content=payload,
            headers={
                "Content-Type": "application/json",
                "X-AiDeven-Timestamp": ts,
                "X-AiDeven-Signature": f"sha256={sig}",
            },
        )
        self.assertEqual(ok_resp.status_code, 200)
        self.assertEqual(ok_resp.json()["simulated_http_for_visitors"], 503)

        bad_resp = client.post(
            "/api/sites/test-switch/target",
            content=payload,
            headers={
                "Content-Type": "application/json",
                "X-AiDeven-Timestamp": ts,
                "X-AiDeven-Signature": "sha256=wrong",
            },
        )
        self.assertEqual(bad_resp.status_code, 401)

        # Pause travellounge -> outreach email is halted -> resume travellounge cleanly
        try:
            p = client.post("/api/sites/travellounge/pause", json={"reason": "Unit test outage"})
            self.assertEqual(p.status_code, 200)
            self.assertEqual(p.json()["status"], "paused")

            mail = client.post("/api/deals/send-email", json={"to": "desk@travellounge.mu", "subject": "Test"})
            self.assertEqual(mail.status_code, 200)
            self.assertTrue(mail.json().get("paused_client"))
            self.assertEqual(mail.json().get("status"), "paused_client")
        finally:
            r = client.post("/api/sites/travellounge/resume", json={})
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()["status"], "active")
            # Remove test-generated incident rows so production Site Monitor stays clean
            try:
                from contextlib import closing
                import sqlite3
                from local_ai.db_core import MAU_DB_PATH
                with closing(sqlite3.connect(str(MAU_DB_PATH), timeout=10.0)) as conn:
                    conn.execute("DELETE FROM site_incidents WHERE summary LIKE '%Unit test outage%'")
                    conn.commit()
            except Exception:
                pass


if __name__ == "__main__":
    unittest.main()
