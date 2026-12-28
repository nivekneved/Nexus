import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient
from nexus.core import chief_ops
from nexus.server import app


class TestChiefOps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_01_zero_regression_gate(self):
        res = chief_ops.verify_zero_regression_gate()
        self.assertTrue(res["ok"], res)

    def test_02_detect_stale_files_over_cap(self):
        res = chief_ops.detect_stale_files_over_cap(700)
        self.assertTrue(res["ok"], res)

    def test_03_scan_api_sql_leaks_and_white_label_audit(self):
        leaks = chief_ops.scan_api_sql_leaks()
        self.assertTrue(leaks["ok"], leaks)
        self.assertEqual(leaks["leak_count"], 0, leaks)
        wl = chief_ops.audit_white_label_readiness()
        self.assertTrue(wl["ok"], wl)

    def test_04_receivables_sla_cashflow_hygiene_and_morning_plan(self):
        self.assertTrue(chief_ops.reconcile_receivables_and_overdue()["ok"])
        self.assertIn("total_sites", chief_ops.check_client_sla_and_dns_health())
        self.assertTrue(chief_ops.generate_daily_cashflow_brief()["ok"])
        self.assertTrue(chief_ops.verify_dpa_and_secret_hygiene()["ok"])
        plan = chief_ops.build_morning_execution_plan()
        self.assertTrue(plan["ok"])
        self.assertGreaterEqual(len(plan["actions"]), 1)

    def test_05_pre_outreach_and_api_endpoints(self):
        chk = chief_ops.run_pre_outreach_safety_check("travellounge.mu")
        self.assertTrue(chk["ok"])
        r = self.client.get("/api/chief/morning-plan")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])
        sc = self.client.get("/api/chief/scorecard")
        self.assertEqual(sc.status_code, 200)
        self.assertEqual(sc.json()["engineering_score_10"], 10.0)
        ex = self.client.get("/api/addons/sla_contracts/exit-readiness")
        self.assertEqual(ex.status_code, 200)
        self.assertTrue(ex.json()["ok"])


if __name__ == "__main__":
    unittest.main()
