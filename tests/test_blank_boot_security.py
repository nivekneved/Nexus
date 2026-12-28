"""
Blank-boot, GET-auth, and zero-founder-leak verification tests.
"""
from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient


class TestBlankBootAndSecurity(unittest.TestCase):
    def test_default_tenant_config_has_no_founder_pii(self) -> None:
        from nexus.core.tenant_config import _DEFAULT_CONFIG

        blob = str(_DEFAULT_CONFIG).lower()
        for forbidden in ("deven pawaray", "pamela pawaray", "000450431134", "000443260370", "58169420", "kevinadlib", "mcblmumu"):
            self.assertNotIn(forbidden, blob)

    def test_get_api_requires_session_token_on_localhost(self) -> None:
        from nexus.server import app

        client = TestClient(app, base_url="http://127.0.0.1:8000")
        r_health = client.get("/api/health")
        self.assertEqual(r_health.status_code, 200)

        r_unauth = client.get("/api/addons/list")
        self.assertEqual(r_unauth.status_code, 401)

    def test_music_hub_empty_db_has_zero_seed_rows_and_zero_royalties(self) -> None:
        from addons.music_hub import repo, router

        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "empty_mau.db"
            # Create empty transactions_ledger so sales metric query succeeds
            import sqlite3
            from contextlib import closing
            with closing(sqlite3.connect(str(db_path))) as conn:
                conn.execute("CREATE TABLE transactions_ledger (description TEXT, amount_mur REAL)")
                conn.commit()
            with patch.dict(os.environ, {"MAU_DB_PATH": str(db_path)}):
                res = router.api_music_catalog()
                self.assertTrue(res["ok"])
                self.assertEqual(res["count"], 0)
                self.assertEqual(res["releases"], [])
                self.assertEqual(res["royalties"]["total_earnings_usd"], 0.0)
                self.assertEqual(repo.list_releases_with_sales(), [])

    def test_first_run_setup_env_quoting(self) -> None:
        from scripts.first_run_setup import _format_env_value

        self.assertEqual(_format_env_value("simple"), "simple")
        self.assertEqual(_format_env_value("has space"), '"has space"')
        self.assertEqual(_format_env_value("pw#with$hash"), '"pw#with$hash"')
        self.assertEqual(_format_env_value('a"b'), '"a\\"b"')


if __name__ == "__main__":
    unittest.main()
