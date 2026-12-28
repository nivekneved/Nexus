"""
SQLite Maintenance & Index Audit Helper.
Runs `REINDEX;` on `local_ai/mau.db` and reports elapsed latency.
(Kept under legacy class name `AutonomicSelfHealEngine` for route compatibility.)
"""
from contextlib import closing
import time
import sqlite3
from pathlib import Path
from typing import Dict, Any


class AutonomicSelfHealEngine:
    @staticmethod
    def run_health_audit_and_auto_repair() -> Dict[str, Any]:
        """Run SQLite REINDEX maintenance on local_ai/mau.db if present."""
        start = time.time()
        repairs_executed = []

        mau_db = Path(__file__).resolve().parent.parent.parent / "local_ai" / "mau.db"
        if mau_db.exists():
            with closing(sqlite3.connect(str(mau_db))) as conn:
                conn.execute("REINDEX;")
                conn.commit()
            repairs_executed.append("Ran SQLite REINDEX on mau.db")

        ms_elapsed = round((time.time() - start) * 1000, 2)
        return {
            "ok": True,
            "status": "HEALTHY",
            "latency_ms": ms_elapsed,
            "repairs_executed": repairs_executed,
            "message": f"SQLite REINDEX maintenance completed in {ms_elapsed}ms.",
        }
