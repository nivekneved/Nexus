from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest

from fastapi.testclient import TestClient

from nexus.core.artex_guard.guard import ToolGuard
from nexus.core.ops_readiness import (
    check_env_readiness,
    rotate_backups,
    verify_backup_integrity,
)
from nexus.server import app


class TestOpsReadiness(unittest.TestCase):
    def test_creator_override_defaults_false(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            guard = ToolGuard(audit_log_path=Path(tmp) / "audit.jsonl")
            self.assertFalse(guard.creator_override)

    def test_verify_backup_integrity_valid_and_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "sample.db"
            with closing(sqlite3.connect(str(db))) as conn:
                conn.execute("CREATE TABLE entities (id INTEGER PRIMARY KEY, name TEXT)")
                conn.execute("INSERT INTO entities VALUES (1, 'Acme')")
                conn.commit()
            res = verify_backup_integrity(db)
            self.assertTrue(res["ok"])
            self.assertEqual(res["integrity"], "ok")
            self.assertEqual(res["core_counts"]["entities"], 1)

            bad = verify_backup_integrity(Path(tmp) / "does_not_exist.db")
            self.assertFalse(bad["ok"])

    def test_rotate_backups_dry_run_and_apply(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bdir = Path(tmp)
            for i in range(5):
                p = bdir / f"mau_{i}.db"
                p.write_bytes(b"db")
                # Deterministic mtime spacing
                ts = time.time() - (5 - i) * 60
                import os
                os.utime(p, (ts, ts))

            dry = rotate_backups(bdir, keep_latest=2, dry_run=True)
            self.assertTrue(dry["ok"])
            self.assertEqual(dry["total"], 5)
            self.assertEqual(len(dry["candidates"]), 3)
            self.assertEqual(len(dry["deleted"]), 0)
            self.assertEqual(len(list(bdir.glob("*.db"))), 5)

            applied = rotate_backups(bdir, keep_latest=2, dry_run=False)
            self.assertEqual(len(applied["deleted"]), 3)
            self.assertEqual(len(list(bdir.glob("*.db"))), 2)

    def test_check_env_readiness_and_endpoint(self) -> None:
        res = check_env_readiness()
        self.assertTrue(res["ok"])
        self.assertIn("disk_free_gb", res)
        self.assertIn("warnings", res)

        client = TestClient(app)
        r = client.get("/api/system/readiness")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])


if __name__ == "__main__":
    unittest.main()
