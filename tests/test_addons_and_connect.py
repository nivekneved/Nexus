import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi import FastAPI
from fastapi.testclient import TestClient

from nexus.core import addon_loader
from nexus.server import app


class TestAddonsAndConnect(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_addons_list_endpoint(self):
        r = self.client.get("/api/addons/list")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertTrue(d["ok"])
        self.assertIsInstance(d["addons"], list)

    def test_addon_loader_discovers_and_mounts_temp_addon(self):
        with tempfile.TemporaryDirectory() as tmp:
            addons_root = Path(tmp)
            sample_dir = addons_root / "sample_ping"
            sample_dir.mkdir(parents=True)
            (sample_dir / "addon.json").write_text(
                json.dumps({"id": "sample_ping", "name": "Sample Ping", "version": "1.0.0", "enabled": True}),
                encoding="utf-8",
            )
            (sample_dir / "router.py").write_text(
                "from fastapi import APIRouter\n"
                "router = APIRouter(prefix='/api/addons/sample_ping')\n"
                "@router.get('/ping')\n"
                "def ping():\n"
                "    return {'ok': True, 'addon': 'sample_ping'}\n",
                encoding="utf-8",
            )
            (sample_dir / "tools.py").write_text(
                "def hello(): return {'ok': True}\n"
                "TOOLS = {'hello': hello}\n",
                encoding="utf-8",
            )

            orig_dir = addon_loader.ADDONS_DIR
            try:
                addon_loader.ADDONS_DIR = addons_root
                found = addon_loader.discover_addons()
                self.assertEqual(len(found), 1)
                self.assertEqual(found[0]["id"], "sample_ping")

                test_app = FastAPI()
                mounted = addon_loader.mount_addons(test_app)
                self.assertEqual(mounted, ["sample_ping"])

                tools = addon_loader.get_addon_tools()
                self.assertIn("sample_ping", tools)
                self.assertIn("hello", tools["sample_ping"])

                tc = TestClient(test_app)
                resp = tc.get("/api/addons/sample_ping/ping")
                self.assertEqual(resp.status_code, 200)
                self.assertEqual(resp.json()["addon"], "sample_ping")
            finally:
                addon_loader.ADDONS_DIR = orig_dir

    def test_vertical_addons_activate_and_deactivate(self):
        from fastapi.testclient import TestClient
        from nexus.server import app
        tc = TestClient(app)
        r = tc.get("/api/addons/list")
        self.assertEqual(r.status_code, 200)
        ids = {a["id"] for a in r.json()["addons"]}
        for req_id in ("ebooks_hub", "music_hub", "webapps_hub", "sla_contracts"):
            self.assertIn(req_id, ids)
        # Toggle webapps_hub off and back on cleanly
        off = tc.post("/api/addons/webapps_hub/toggle", json={"enabled": False})
        self.assertEqual(off.status_code, 200)
        self.assertFalse(off.json()["enabled"])
        on = tc.post("/api/addons/webapps_hub/toggle", json={"enabled": True})
        self.assertEqual(on.status_code, 200)
        self.assertTrue(on.json()["enabled"])

    def test_connect_menu_consolidation_in_index_html(self):
        static_dir = ROOT_DIR / "nexus" / "static"
        html = (static_dir / "index.html").read_text(encoding="utf-8")
        for p in sorted((static_dir / "partials").glob("*.html")):
            html += "\n" + p.read_text(encoding="utf-8")
        self.assertIn('id="grp-connect"', html)
        self.assertIn('id="addonsHubGrid"', html)
        for ws in ("ws-unified-inbox", "openWhatsAppBriefPage", "ws-target-intel", "ws-overdue-chaser"):
            self.assertIn(ws, html)

    def test_runtime_run_tool_executes_addon_tool(self):
        from copilot.runtime import run_tool
        with tempfile.TemporaryDirectory() as tmp:
            addons_root = Path(tmp)
            sample_dir = addons_root / "sample_ping"
            sample_dir.mkdir(parents=True)
            (sample_dir / "addon.json").write_text(
                json.dumps({"id": "sample_ping", "name": "Sample Ping", "version": "1.0.0", "enabled": True}),
                encoding="utf-8",
            )
            (sample_dir / "tools.py").write_text(
                "def ping_addon(name='world'): return {'pong': name}\n"
                "TOOLS = {'ping_addon': ping_addon}\n",
                encoding="utf-8",
            )
            orig_dir = addon_loader.ADDONS_DIR
            try:
                addon_loader.ADDONS_DIR = addons_root
                res = run_tool("sample_ping", "ping_addon", name="nexus")
                self.assertTrue(res["ok"])
                self.assertEqual(res["result"]["pong"], "nexus")
            finally:
                addon_loader.ADDONS_DIR = orig_dir

    def test_vertical_addons_activate_and_deactivate(self):
        from fastapi.testclient import TestClient
        from nexus.server import app
        tc = TestClient(app)
        r = tc.get("/api/addons/list")
        self.assertEqual(r.status_code, 200)
        ids = {a["id"] for a in r.json()["addons"]}
        for req_id in ("ebooks_hub", "music_hub", "webapps_hub", "sla_contracts"):
            self.assertIn(req_id, ids)
        # Toggle webapps_hub off and back on cleanly
        off = tc.post("/api/addons/webapps_hub/toggle", json={"enabled": False})
        self.assertEqual(off.status_code, 200)
        self.assertFalse(off.json()["enabled"])
        on = tc.post("/api/addons/webapps_hub/toggle", json={"enabled": True})
        self.assertEqual(on.status_code, 200)
        self.assertTrue(on.json()["enabled"])


if __name__ == "__main__":
    unittest.main()
