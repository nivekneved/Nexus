from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from nexus.core.llm_router import chat_with_fallback, probe_llm_provider_health
from nexus.data.billing_ops import (
    generate_recurring_sla_invoices,
    get_cashflow_reconciliation_report,
)
from tests._network_guard import mock_network_guard


class TestBatch3Ops(unittest.TestCase):
    def test_probe_and_fallback_respect_local_only(self) -> None:
        with mock_network_guard():
            p_bad = probe_llm_provider_health("nonexistent_llm")
            self.assertFalse(p_bad["ok"])
            self.assertEqual(p_bad["status"], "unsupported")

            p_cloud = probe_llm_provider_health("anthropic")
            self.assertFalse(p_cloud["ok"])
            self.assertTrue(p_cloud.get("blocked_local_only"))

            fb = chat_with_fallback("hi", provider_order=("anthropic", "openai", "xai"))
            self.assertFalse(fb["ok"])
            self.assertTrue(all(a["reason"] == "blocked_local_only" for a in fb["attempts"]))

    def test_cashflow_reconciliation_and_sla_invoice_idempotency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "bill.db"
            with closing(sqlite3.connect(str(db))) as conn:
                conn.execute(
                    "CREATE TABLE financial_documents (id INTEGER PRIMARY KEY, doc_type TEXT, doc_number TEXT, client_name TEXT, total_mur REAL, issue_date TEXT, status TEXT)"
                )
                conn.execute(
                    "CREATE TABLE transactions_ledger (id INTEGER PRIMARY KEY, amount_mur REAL, tx_date TEXT)"
                )
                conn.execute(
                    "CREATE TABLE sla_contracts (id INTEGER PRIMARY KEY, client_name TEXT, platform_name TEXT, monthly_fee_mur REAL, status TEXT)"
                )
                conn.execute(
                    "INSERT INTO financial_documents VALUES (1, 'invoice', 'INV-001', 'Acme Ltd', 15000, '2026-12-01', 'unpaid')"
                )
                conn.execute("INSERT INTO transactions_ledger VALUES (1, 10000, '2026-12-05')")
                conn.execute(
                    "INSERT INTO sla_contracts VALUES (7, 'Travel Lounge', 'WebApp', 8400, 'active')"
                )
                conn.execute(
                    "INSERT INTO sla_contracts VALUES (8, 'Paused Co', 'WebApp', 5000, 'paused')"
                )
                conn.commit()

            rec = get_cashflow_reconciliation_report("2026-12", db_path=db)
            self.assertTrue(rec["ok"])
            self.assertEqual(rec["invoiced_total_mur"], 15000.0)
            self.assertEqual(rec["collected_total_mur"], 10000.0)
            self.assertEqual(rec["gap_mur"], 5000.0)
            self.assertEqual(rec["unpaid_count"], 1)

            dry = generate_recurring_sla_invoices("2026-12-01", dry_run=True, db_path=db)
            self.assertEqual(len(dry["generated"]), 1)
            self.assertEqual(len(dry["skipped"]), 1)

            live1 = generate_recurring_sla_invoices("2026-12-01", dry_run=False, db_path=db)
            self.assertEqual(len(live1["generated"]), 1)
            self.assertEqual(live1["generated"][0]["doc_number"], "SLA-2026-12-7")

            live2 = generate_recurring_sla_invoices("2026-12-01", dry_run=False, db_path=db)
            self.assertEqual(len(live2["generated"]), 0)
            self.assertEqual(len(live2["skipped"]), 2)


if __name__ == "__main__":
    unittest.main()
