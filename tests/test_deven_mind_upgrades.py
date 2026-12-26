"""Unit tests verifying all aiDeven software upgrades (Deven Mind, Sovereign Routing, Security, Bug Fixes)."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "nexus") not in sys.path:
    sys.path.insert(0, str(ROOT / "nexus"))


class TestDevenMindUpgrades(unittest.TestCase):
    def test_01_deven_persona_kernel_is_compact_and_complete(self):
        from copilot.deven_mind import get_deven_persona_kernel
        kernel = get_deven_persona_kernel()
        self.assertLess(len(kernel), 2200, "Kernel must fit comfortably in compact local context windows")
        for phrase in ("Safe Foundation First", "Principled Good", "Professor Frame", "Kreol Morisien", "Expo EAS"):
            self.assertIn(phrase, kernel)

    def test_02_preference_retrieval_and_learning(self):
        from copilot.deven_mind import load_preferences, record_preference, retrieve_relevant_preferences, build_local_system_prompt
        with tempfile.TemporaryDirectory() as td:
            pref_path = Path(td) / "prefs.jsonl"
            prefs = load_preferences(pref_path)
            self.assertGreaterEqual(len(prefs), 10)

            top_outreach = retrieve_relevant_preferences("Write a cold email to a Mauritian CEO", top_k=2, path=pref_path)
            self.assertTrue(top_outreach)
            self.assertIn("outreach", top_outreach[0]["tags"])

            # Record a brand-new preference and verify it retrieves immediately
            record_preference(
                situation="Choosing between local Ollama and cloud API for private medical notes",
                preferred="Always keep private notes 100% local on Ollama with zero cloud leakage.",
                rejected="Upload the patient notes to a third-party cloud API.",
                principle="Strict Local Sovereignty",
                tags=["privacy", "medical", "ollama", "local"],
                path=pref_path,
            )
            top_priv = retrieve_relevant_preferences("private medical notes local ollama", top_k=1, path=pref_path)
            self.assertEqual(top_priv[0]["principle"], "Strict Local Sovereignty")

            sys_prompt = build_local_system_prompt("Draft a cold email to a CEO in Mauritius")
            self.assertIn("Relevant examples of how Deven thinks", sys_prompt)

    def test_03_honest_voice_alignment_auditor(self):
        from copilot.deven_mind import audit_deven_alignment
        good = "Dear Mr. Patel,\n\nI am not writing to sell you anything. Would you share 2 minutes of advice?\n\nRespectfully,\nDeven"
        bad = (
            "Certainly! Here is a great question! As an AI, I'd be happy to help you leverage paradigm synergy "
            "and delve into a rich tapestry of disruptive innovation and holistic ecosystem thought leadership. " * 4
        )
        good_res = audit_deven_alignment(good)
        bad_res = audit_deven_alignment(bad)
        self.assertTrue(good_res["passed"])
        self.assertGreaterEqual(good_res["score"], 0.9)
        self.assertFalse(bad_res["passed"])
        self.assertLess(bad_res["score"], 0.5, "Must NOT have an artificial 0.5 floor!")

    def test_04_smart_tool_routing_caps_tool_count(self):
        from copilot.runtime import select_relevant_tool_schemas
        routed = select_relevant_tool_schemas("check my client bandwidth and weekly hours commitments", max_tools=5)
        self.assertLessEqual(len(routed), 5)
        self.assertGreaterEqual(len(routed), 1)
        names = [t["function"]["name"] for t in routed]
        self.assertTrue(any("bandwidth_guardian" in n for n in names), f"Expected bandwidth_guardian in {names}")

    def test_05_sovereign_local_only_blocks_cloud_gemini(self):
        from copilot.runtime import chat_gemini
        prev = os.environ.get("AIDEVEN_SOVEREIGN_LOCAL_ONLY")
        try:
            os.environ["AIDEVEN_SOVEREIGN_LOCAL_ONLY"] = "true"
            res = chat_gemini("hello")
            self.assertFalse(res["ok"])
            self.assertEqual(res["provider"], "blocked_cloud")
        finally:
            if prev is None:
                os.environ.pop("AIDEVEN_SOVEREIGN_LOCAL_ONLY", None)
            else:
                os.environ["AIDEVEN_SOVEREIGN_LOCAL_ONLY"] = prev

    def test_06_conversations_store_sync_imap_replies_exists(self):
        from copilot.conversations_store import ConversationsStore
        with tempfile.TemporaryDirectory() as td:
            store = ConversationsStore(db_path=Path(td) / "conv.db")
            self.assertTrue(hasattr(store, "sync_imap_replies"))
            self.assertTrue(callable(store.sync_imap_replies))

    def test_07_security_hardening_unsandboxed_dead_modules_purged(self):
        self.assertFalse((ROOT / "nexus" / "core" / "agent_internet_bridge.py").exists())
        self.assertFalse((ROOT / "nexus" / "core" / "base_agent.py").exists())
        self.assertFalse((ROOT / "nexus" / "agents").exists())
        self.assertTrue((ROOT / "nexus" / "core" / "artex_guard").is_dir())

    def test_08_server_mind_api_endpoints(self):
        from fastapi.testclient import TestClient
        from nexus.server import app
        client = TestClient(app)
        r_status = client.get("/api/mind/status")
        self.assertEqual(r_status.status_code, 200)
        body = r_status.json()
        self.assertTrue(body["ok"])
        self.assertGreaterEqual(body["preferences_count"], 10)

        r_prefs = client.get("/api/mind/preferences?q=cold%20email%20ceo")
        self.assertEqual(r_prefs.status_code, 200)
        self.assertGreaterEqual(r_prefs.json()["count"], 1)

        r_audit = client.post("/api/mind/audit", json={"text": "Dear Mr. Lee,\n\nWould you share 2 minutes of advice?\n\nRespectfully,\nDeven"})
        self.assertEqual(r_audit.status_code, 200)
        self.assertTrue(r_audit.json()["passed"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
