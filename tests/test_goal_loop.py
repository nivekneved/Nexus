import sys
from pathlib import Path
import unittest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient
from copilot.goal_loop import critique_step_output, run_recursive_goal_loop
from nexus.server import app


class TestGoalLoop(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_critique_flags_placeholder_and_failure(self):
        bad = critique_step_output(
            "Launch B2B audit",
            "Draft outreach",
            {"ok": False, "note": "Sample E2E"},
        )
        self.assertFalse(bad["passed"])
        self.assertLess(bad["score"], 0.8)
        self.assertTrue(len(bad["issues"]) >= 1)
        self.assertIn("Refine", bad["next_prompt"])

    def test_critique_passes_concrete_output(self):
        good = critique_step_output(
            "Fetch revenue metrics",
            "Metrics check",
            {"ok": True, "total_mur": 63500, "verified_count": 4, "currency": "MUR"},
        )
        self.assertTrue(good["passed"])
        self.assertGreaterEqual(good["score"], 0.8)
        self.assertEqual(good["issues"], [])

    def test_recursive_goal_loop_autonomous_metrics(self):
        res = run_recursive_goal_loop("Fetch revenue metrics", max_iterations=2)
        self.assertTrue(res["ok"])
        self.assertEqual(res["status"], "completed")
        self.assertGreaterEqual(res["iterations_run"], 1)
        self.assertEqual(res["awaiting_approval_task_ids"], [])

    def test_recursive_goal_loop_respects_level2_hitl_gate(self):
        res = run_recursive_goal_loop("Draft and reach out email to hospitality CEO", max_iterations=3)
        self.assertTrue(res["ok"])
        self.assertEqual(res["status"], "awaiting_approval")
        self.assertTrue(len(res["awaiting_approval_task_ids"]) >= 1)

    def test_goal_loop_api_endpoints(self):
        r = self.client.post("/api/goal-loop/run", json={"goal": "Fetch revenue metrics", "max_iterations": 2})
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertTrue(d["ok"])
        obj_id = d["objective_id"]

        r2 = self.client.get(f"/api/goal-loop/status/{obj_id}")
        self.assertEqual(r2.status_code, 200)
        d2 = r2.json()
        self.assertTrue(d2["ok"])
        self.assertEqual(d2["objective"]["id"], obj_id)
        self.assertGreaterEqual(len(d2["tasks"]), 1)


if __name__ == "__main__":
    unittest.main()
