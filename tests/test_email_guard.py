from contextlib import closing
import sqlite3
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from nexus.core.email_guard import (
    ensure_suppression_schema,
    is_valid_email_syntax,
    sanitize_mau_db_emails,
    suppress_email_or_domain,
    validate_outbound_email,
)
from nexus.server import app


class TestEmailGuard(unittest.TestCase):
    def test_syntax_and_synthetic_blocking(self) -> None:
        self.assertTrue(is_valid_email_syntax("karan.juglall@med360.mu"))
        self.assertFalse(is_valid_email_syntax("%20ltd%20karan.juglall@med360.mu"))
        self.assertFalse(is_valid_email_syntax("bad email@med360.mu"))

        res_syn = validate_outbound_email("contact@client1801.mu", check_mx=False)
        self.assertFalse(res_syn["ok"])
        self.assertTrue(res_syn["blocked_bounce"])

        res_disp = validate_outbound_email("anyone@mailinator.com", check_mx=False)
        self.assertFalse(res_disp["ok"])
        self.assertTrue(res_disp["blocked_bounce"])

    def test_suppression_and_sanitize_db(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "test_mau.db"
            conn = sqlite3.connect(str(db))
            conn.execute(
                """CREATE TABLE entities (
                    id INTEGER PRIMARY KEY,
                    legal_name TEXT,
                    domains TEXT,
                    emails TEXT,
                    mx_valid INTEGER DEFAULT 0,
                    remediation_status TEXT DEFAULT ''
                )"""
            )
            conn.execute(
                "INSERT INTO entities VALUES (1, 'Med360 Ltd', 'med360.mu', '%20ltd%20karan.juglall@med360.mu', 0, '')"
            )
            conn.execute(
                "INSERT INTO entities VALUES (2, 'Enterprise Client #1801', 'client1801.mu', 'contact@client1801.mu', 0, '')"
            )
            conn.commit()
            conn.close()

            ensure_suppression_schema(db)
            out = sanitize_mau_db_emails(db_path=db, conv_db_path=Path(tmp) / "missing_conv.db")
            self.assertEqual(out["fixed_syntax_rows"], 1)
            self.assertEqual(out["quarantined_synthetic_rows"], 1)
            self.assertEqual(out["health_after"]["bad_syntax_records"], 0)

            suppress_email_or_domain("dead@bounced-domain.mu", kind="hard_bounce", reason="550 User unknown", db_path=db)
            chk = validate_outbound_email("dead@bounced-domain.mu", check_mx=False, db_path=db)
            self.assertFalse(chk["ok"])
            self.assertIn("Suppressed", chk["reason"])

    def test_send_email_endpoint_blocks_dead_domains(self) -> None:
        client = TestClient(app)
        client.post("/api/creator/override", json={"enabled": True})
        r = client.post("/api/deals/send-email", json={"to_email": "info@client1801.mu", "subject": "Test", "body": "Hi"})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json().get("blocked_bounce"))


if __name__ == "__main__":
    unittest.main()
