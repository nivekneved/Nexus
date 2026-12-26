"""Unit tests for externalized OSINT confidence weights and apply_weights.py."""

from __future__ import annotations

from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from skills.osint.apply_weights import apply_osint_weights
from skills.osint.tools import (
    DEFAULT_CONFIDENCE_WEIGHTS,
    compute_osint_confidence,
    load_confidence_weights,
)


class TestOsintWeights(unittest.TestCase):
    def test_default_weights_file_loads(self) -> None:
        weights = load_confidence_weights()
        self.assertEqual(weights, DEFAULT_CONFIDENCE_WEIGHTS)

    def test_missing_weights_file_falls_back(self) -> None:
        weights = load_confidence_weights("nonexistent_weights_12345.json")
        self.assertEqual(weights, DEFAULT_CONFIDENCE_WEIGHTS)

    def test_compute_confidence_with_custom_weights(self) -> None:
        custom = {
            "site_and_mx": 0.95,
            "site_or_mx_and_socials": 0.80,
            "socials_or_emails_or_mx": 0.55,
            "relevant_hits_only": 0.35,
            "fallback": 0.10,
        }
        self.assertEqual(
            compute_osint_confidence(
                site_ok=True, mx_ok=True, has_socials=False, has_emails=False, relevant_hits=0, weights=custom
            ),
            0.95,
        )
        self.assertEqual(
            compute_osint_confidence(
                site_ok=False, mx_ok=False, has_socials=False, has_emails=False, relevant_hits=3, weights=custom
            ),
            0.35,
        )
        self.assertEqual(
            compute_osint_confidence(
                site_ok=False, mx_ok=False, has_socials=False, has_emails=False, relevant_hits=0, weights=custom
            ),
            0.10,
        )

    def test_apply_osint_weights_updates_db(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            db_path = tmp_dir / "test_mau.db"
            weights_path = tmp_dir / "new_weights.json"
            weights_path.write_text(
                json.dumps(
                    {
                        "weights": {
                            "site_and_mx": 0.98,
                            "site_or_mx_and_socials": 0.82,
                            "socials_or_emails_or_mx": 0.65,
                            "relevant_hits_only": 0.40,
                            "fallback": 0.05,
                        }
                    }
                ),
                encoding="utf-8",
            )

            with closing(sqlite3.connect(str(db_path))) as conn:
                conn.execute(
                    """
                    CREATE TABLE entities (
                        id INTEGER PRIMARY KEY,
                        emails TEXT,
                        social_links TEXT,
                        mx_valid INTEGER,
                        osint_enriched_at TEXT,
                        enrichment_confidence REAL,
                        osint_audit_log TEXT
                    )
                    """
                )
                conn.execute(
                    """
                    INSERT INTO entities (id, emails, social_links, mx_valid, osint_enriched_at, enrichment_confidence, osint_audit_log)
                    VALUES (1, 'info@example.mu', '{}', 1, '2026-12-22T00:00:00Z', 0.9, ?)
                    """,
                    (json.dumps({"fetched_urls": ["https://example.mu"], "search_logs": [{"count": 2}]}),),
                )
                conn.execute(
                    """
                    INSERT INTO entities (id, emails, social_links, mx_valid, osint_enriched_at, enrichment_confidence, osint_audit_log)
                    VALUES (2, '', '{}', 0, '2026-12-22T00:00:00Z', 0.15, ?)
                    """,
                    (json.dumps({"fetched_urls": [], "search_logs": []}),),
                )
                conn.commit()

            dry = apply_osint_weights(weights_path=weights_path, db_path=db_path, dry_run=True, backup=False)
            self.assertTrue(dry["ok"])
            self.assertEqual(dry["processed"], 2)
            self.assertEqual(dry["updated"], 2)

            applied = apply_osint_weights(weights_path=weights_path, db_path=db_path, dry_run=False, backup=False)
            self.assertTrue(applied["ok"])
            self.assertEqual(applied["updated"], 2)

            with closing(sqlite3.connect(str(db_path))) as conn:
                rows = conn.execute("SELECT id, enrichment_confidence FROM entities ORDER BY id").fetchall()
            self.assertEqual(rows, [(1, 0.98), (2, 0.05)])


if __name__ == "__main__":
    unittest.main()
