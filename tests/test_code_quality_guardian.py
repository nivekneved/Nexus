"""Unit tests for skills/code_quality_guardian/tools.py."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from skills.code_quality_guardian.tools import (
    audit_diff_constraints,
    audit_ui_ux_standards,
    check_doc_and_skill_drift,
    run_regression_gate,
    scan_secret_and_xss_leaks,
)


class TestCodeQualityGuardian(unittest.TestCase):
    def test_check_doc_and_skill_drift_passes(self) -> None:
        res = check_doc_and_skill_drift()
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["missing_tools"], [])
        self.assertEqual(res["undocumented_in_cheatsheet"], [])

    def test_scan_secret_and_xss_leaks_detects_leaks_on_temp_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.tsx"
            p.write_text(
                'const k = "AIzaSyDummyKeyValue12345678901234567890";\n'
                'export function X() { return <div dangerouslySetInnerHTML={{ __html: "x" }} />; }\n',
                encoding="utf-8",
            )
            res = scan_secret_and_xss_leaks(tmp)
            self.assertFalse(res["ok"])
            self.assertEqual(len(res["secret_hits"]), 1)
            self.assertEqual(len(res["xss_review_hits"]), 1)

    def test_run_regression_gate_compile_only(self) -> None:
        res = run_regression_gate(run_tests=False)
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["compile_errors"], [])
        self.assertGreater(res["compiled_files"], 40)

    def test_audit_diff_constraints_non_git_safe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = audit_diff_constraints(tmp)
            self.assertTrue(res["ok"])
            self.assertFalse(res["git_repo"])

    def test_audit_ui_ux_standards_passes(self) -> None:
        res = audit_ui_ux_standards()
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["violations"], [])

    def test_audit_html_js_integrity_zero_dead_links(self) -> None:
        from skills.code_quality_guardian.tools import audit_html_js_integrity
        res = audit_html_js_integrity()
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["missing_fns"], [])
        self.assertEqual(res["missing_ws"], [])

    def test_local_get_api_endpoints_no_500(self) -> None:
        from fastapi.testclient import TestClient
        from nexus.server import app
        skip_external = {"/api/brief/morning", "/api/news/mauritius", "/api/quant/binance", "/api/quant/binance/screen", "/api/quant/binance/backtest", "/api/jobs/search-boards"}
        client = TestClient(app)
        errors = []
        for route in app.routes:
            if "GET" in getattr(route, "methods", set()) and "{" not in route.path and route.path.startswith("/api/") and route.path not in skip_external:
                resp = client.get(route.path)
                if resp.status_code >= 500:
                    errors.append((route.path, resp.status_code))
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
