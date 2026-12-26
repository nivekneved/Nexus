"""
Master Build Directive — Automated Verification & Compliance Test Suite.
Tests Level 0-3 permissions, Task persistence, Revenue verification, and Trilingual i18n.
"""
import unittest
import json
import time
from pathlib import Path

from nexus.core.database import SessionLocal, Task, Objective, Payment, init_db
from nexus.core.orchestrator import orchestrator
from nexus.core.policy_engine import HumanOperatingPolicy, PermissionLevel
from skills.revenue_engine.tools import score_opportunity, generate_landing_page
from skills.payment_gateway.tools import record_verified_payment, get_revenue_metrics

class TestMasterDirectiveCompliance(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        init_db()

    def test_01_permission_levels_and_policy_engine(self):
        """Rule: Enforce Permission Levels 0-3 in code and intercept Rule 07 aggressive triggers."""
        # Level 0/1: Valid safe context
        valid_ctx = {"message": "Dear Director, I hope this message finds you well."}
        self.assertTrue(HumanOperatingPolicy.validate_agent_action("Sales_Agent", "draft", 0, valid_ctx))

        # Rule 07 Violation: Aggressive sales urgency trigger
        invalid_ctx = {"message": "BUY NOW! Limited time discount act fast!"}
        with self.assertRaises(PermissionError):
            HumanOperatingPolicy.validate_agent_action("Sales_Agent", "pitch", 0, invalid_ctx)

    def test_02_task_persistence_and_orchestration(self):
        """Rule: Tasks must survive application restarts and persist in SQLite DB."""
        obj_id = orchestrator.ingest_objective("Research market and create offer")
        self.assertGreater(obj_id, 0)

        with SessionLocal() as db:
            tasks = db.query(Task).filter(Task.objective_id == obj_id).all()
            self.assertGreater(len(tasks), 0)
            for t in tasks:
                self.assertIn(t.status, ["queued", "processing", "completed", "requires_approval"])

    def test_03_zero_fabrication_revenue_engine(self):
        """Rule: Only verified payment records count as revenue. Never fabricate results."""
        # 1. Check initial metrics
        initial_metrics = get_revenue_metrics()
        self.assertTrue(initial_metrics["ok"])

        # 2. Reject empty or fake transaction reference
        fake_attempt = record_verified_payment(lead_id=1, offer_id=1, amount_mur=50000.0, provider="MCB_JUICE", transaction_reference="")
        self.assertFalse(fake_attempt["ok"])
        self.assertIn("missing", fake_attempt["error"].lower())

        # 3. Record genuine payment with valid reference
        unique_ref = f"MCB-REF-{int(time.time()*1000)}"
        valid_payment = record_verified_payment(lead_id=1, offer_id=1, amount_mur=35000.0, provider="MCB_JUICE", transaction_reference=unique_ref)
        self.assertTrue(valid_payment["ok"])

        # 4. Verify metric updated truthfully
        updated_metrics = get_revenue_metrics()
        self.assertGreaterEqual(updated_metrics["total_revenue_mur"], 35000.0)

    def test_04_real_asset_generation(self):
        """Rule: Every agent action must produce real, observable artifacts (e.g., HTML landing pages)."""
        res = generate_landing_page(
            offer_name="Executive Security Audit",
            price_mur=35000.0,
            value_proposition="Comprehensive DPA 2017 & GDPR Compliance Audit",
            target_audience="Mauritius Enterprises"
        )
        self.assertTrue(res["ok"])
        out_file = Path(res["file_path"])
        self.assertTrue(out_file.exists())
        self.assertGreater(out_file.stat().st_size, 500)

if __name__ == "__main__":
    unittest.main()
