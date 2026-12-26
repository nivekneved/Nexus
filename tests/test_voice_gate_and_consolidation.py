"""Tests for SYSTEM_PROMPT.md, brand_brief.json sync, voice_gate, and skill consolidation."""

from __future__ import annotations

import json
from pathlib import Path
import unittest

from copilot.runtime import discover_skills, load_system_prompt
from copilot.voice_gate import apply_deven_voice
from skills.rapid_cashflow_hunter.tools import draft_warm_outreach


class TestVoiceGateAndConsolidation(unittest.TestCase):
    def test_system_prompt_exists_and_loaded(self) -> None:
        prompt = load_system_prompt()
        self.assertIn("No High Nose", prompt)
        self.assertIn("000450431134", prompt)

    def test_brand_brief_synced_to_10_products(self) -> None:
        brief_path = Path(__file__).resolve().parent.parent / "copilot" / "brand_brief.json"
        data = json.loads(brief_path.read_text(encoding="utf-8"))
        self.assertEqual(data["brand_voice_and_content_strategy"]["tiktok_handle"], "@powerraynutrition")
        self.assertEqual(len(data["proprietary_portfolio"]), 10)

    def test_voice_gate_strips_ai_filler_and_jargon(self) -> None:
        raw = "I hope this message finds you well.\n\nWe can unlock synergy and be a game-changer."
        res = apply_deven_voice(raw, context="test")
        self.assertNotIn("finds you well", res["text"].lower())
        self.assertNotIn("synergy", res["text"].lower())
        self.assertNotIn("game-changer", res["text"].lower())
        self.assertEqual(res["voice_audit"]["remaining_jargon"], [])

    def test_rapid_cashflow_hunter_uses_deven_voice(self) -> None:
        out = draft_warm_outreach("John Doe", "Acme Ltd", language="both")
        self.assertNotIn("finds you well", out["message_en"].lower())
        self.assertNotIn("bonne santé", out["message_fr"].lower())
        self.assertIn("voice_audit_en", out)
        self.assertIn("voice_audit_fr", out)

    def test_consolidated_billing_and_osint_tools(self) -> None:
        skills = discover_skills()
        self.assertIn("record_verified_payment", skills["financial_invoice_pack"]["tools"])
        self.assertIn("get_revenue_metrics", skills["financial_invoice_pack"]["tools"])
        self.assertIn("search_public_linkedin_executives", skills["osint"]["tools"])

    def test_transactions_list_returns_mau_db_rows(self) -> None:
        from fastapi.testclient import TestClient
        from nexus.server import app

        resp = TestClient(app).get("/api/transactions/list")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["ok"])
        self.assertGreater(data["count"], 0)
        self.assertEqual(len(data["transactions"]), data["count"])

    def test_product_client_detail_endpoint(self) -> None:
        from fastapi.testclient import TestClient
        from nexus.server import app

        client = TestClient(app)
        r1 = client.get("/api/products/client-detail?product_id=travellounge")
        self.assertEqual(r1.status_code, 200)
        d1 = r1.json()
        self.assertTrue(d1["ok"])
        self.assertGreaterEqual(len(d1["products"]), 1)
        self.assertIsNotNone(d1["site"])

        r2 = client.get("/api/products/client-detail?product_id=ennrevennsourir")
        self.assertEqual(r2.status_code, 200)
        d2 = r2.json()
        self.assertTrue(d2["ok"])
        self.assertGreaterEqual(len(d2["products"]), 1)
        self.assertEqual(d2["sales_page_url"], "/output/products/web_apps/ennrevennsourir/index.html")
        self.assertIn("React.js", d2["datasheet_parsed"]["stack_chips"])
        self.assertGreaterEqual(len(d2["datasheet_parsed"]["overview_paragraphs"]), 2)
        page = client.get(d2["sales_page_url"])
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.headers.get("x-frame-options"), "SAMEORIGIN")

    def test_creator_override_activates_abliterated_model(self) -> None:
        import os
        from unittest.mock import patch
        from copilot.runtime import resolve_best_ollama_model

        fake_models = ["qwen2.5:7b", "huihui_ai/qwen2.5-abliterate:7b"]
        prev = os.environ.get("AIDEVEN_CREATOR_OVERRIDE")
        try:
            with patch("copilot.runtime.list_installed_ollama_models", return_value=fake_models):
                os.environ["AIDEVEN_CREATOR_OVERRIDE"] = "false"
                self.assertEqual(resolve_best_ollama_model(), "qwen2.5:7b")
                os.environ["AIDEVEN_CREATOR_OVERRIDE"] = "true"
                self.assertEqual(resolve_best_ollama_model(), "huihui_ai/qwen2.5-abliterate:7b")
        finally:
            if prev is None:
                os.environ.pop("AIDEVEN_CREATOR_OVERRIDE", None)
            else:
                os.environ["AIDEVEN_CREATOR_OVERRIDE"] = prev

    def test_local_model_catalog_and_selection(self) -> None:
        from unittest.mock import patch
        from fastapi.testclient import TestClient
        from copilot.runtime import format_model_label, resolve_best_ollama_model, set_selected_ollama_model
        from nexus.server import app

        self.assertIn("Coding & Reasoning", format_model_label("qwen2.5-coder:7b"))
        self.assertIn("Fast Local", format_model_label("qwen2.5:3b"))

        fake_models = ["coder7b:latest", "qwen2.5-coder:7b", "qwen2.5:3b"]
        client = TestClient(app)
        try:
            with patch("copilot.runtime.list_installed_ollama_models", return_value=fake_models):
                r = client.get("/api/copilot/models")
                self.assertEqual(r.status_code, 200)
                d = r.json()
                self.assertTrue(d["ok"])
                self.assertEqual(len(d["models"]), 3)

                sel = client.post("/api/copilot/models/select", json={"model": "coder7b:latest"})
                self.assertEqual(sel.status_code, 200)
                self.assertEqual(sel.json()["selected_model"], "coder7b:latest")
                self.assertEqual(resolve_best_ollama_model(), "coder7b:latest")
        finally:
            set_selected_ollama_model("")


if __name__ == "__main__":
    unittest.main()
