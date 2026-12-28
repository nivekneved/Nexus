from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

import httpx

from nexus.core.http_pool import http_get
from nexus.data.migrations import (
    restore_deleted_record,
    run_db_migrations,
    soft_delete_record,
)
from tests._network_guard import mock_network_guard


class TestMigrationsAndTrash(unittest.TestCase):
    def test_run_db_migrations_idempotent_with_backup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "m.db"
            with closing(sqlite3.connect(str(db))) as conn:
                conn.execute("CREATE TABLE entities (id INTEGER PRIMARY KEY, name TEXT)")
                conn.execute("INSERT INTO entities VALUES (1, 'Acme Ltd')")
                conn.commit()

            first = run_db_migrations(db_path=db, create_backup=True)
            self.assertTrue(first["ok"])
            self.assertEqual(first["applied_now"], [1, 2])
            self.assertTrue(Path(first["backup_file"]).is_file())

            second = run_db_migrations(db_path=db, create_backup=True)
            self.assertTrue(second["ok"])
            self.assertEqual(second["applied_now"], [])
            self.assertEqual(second["backup_file"], "")

    def test_soft_delete_and_restore_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "t.db"
            with closing(sqlite3.connect(str(db))) as conn:
                conn.execute("CREATE TABLE entities (id INTEGER PRIMARY KEY, name TEXT)")
                conn.execute("INSERT INTO entities VALUES (42, 'Keep Me Ltd')")
                conn.commit()

            sd = soft_delete_record("entities", "id", 42, actor="qa", reason="accidental", db_path=db)
            self.assertTrue(sd["ok"])

            with closing(sqlite3.connect(str(db))) as conn:
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM entities").fetchone()[0], 0)

            rs = restore_deleted_record(sd["trash_id"], db_path=db)
            self.assertTrue(rs["ok"])

            with closing(sqlite3.connect(str(db))) as conn:
                row = conn.execute("SELECT id, name FROM entities WHERE id = 42").fetchone()
            self.assertEqual(row, (42, "Keep Me Ltd"))

    def test_soft_delete_rejects_unlisted_table(self) -> None:
        res = soft_delete_record("sqlite_master", "name", "x")
        self.assertFalse(res["ok"])

    def test_mock_network_guard_blocks_external_http(self) -> None:
        with mock_network_guard():
            with self.assertRaises(httpx.ConnectError):
                http_get("https://example.com/")


if __name__ == "__main__":
    unittest.main()
