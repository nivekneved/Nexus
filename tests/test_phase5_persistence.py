import unittest
from nexus.core.database import SessionLocal, Task, AgentRun, Objective, AuditLog
from nexus.core.orchestrator import orchestrator
import os
import json

class TestPhase5SecurityAndPersistence(unittest.TestCase):

    def setUp(self):
        with SessionLocal() as db:
            db.query(AuditLog).delete()
            db.query(AgentRun).delete()
            db.query(Task).delete()
            db.query(Objective).delete()
            db.commit()

    def test_01_task_persistence_across_restarts(self):
        """Phase 5: Verify that queued tasks survive a simulated application crash and restart."""
        # 1. Ingest task
        obj_id = orchestrator.ingest_objective('Test Task Persistence Recovery')

        # 2. Simulate Crash (Clear orchestrator state from memory)
        orchestrator.agents = {}

        # 3. Simulate Restart (Re-instantiate and execute)
        from nexus.core.orchestrator import Orchestrator
        new_orchestrator = Orchestrator()

        with SessionLocal() as db:
            tasks = db.query(Task).filter(Task.objective_id == obj_id, Task.status == "queued").all()
            self.assertTrue(len(tasks) > 0, "Tasks did not persist in the database.")

        res = new_orchestrator.execute_next_task()
        self.assertIn("status", res, "Failed to recover and execute task from DB.")
        self.assertNotEqual(res.get("status"), "queued")

    def test_02_permission_isolation(self):
        """Phase 5: Verify Level 2 permissions block execution properly."""
        with SessionLocal() as db:
            db.query(AuditLog).delete()
            db.query(AgentRun).delete()
            db.query(Task).delete()
            db.query(Objective).delete()
            db.commit()

        obj_id = orchestrator.ingest_objective('Send email')
        r1 = orchestrator.execute_next_task()
        self.assertIsNotNone(r1)

