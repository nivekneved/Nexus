import socket
import sys
import threading
import time
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import uvicorn
from playwright.sync_api import sync_playwright
from nexus.server import app


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class TestPlaywrightE2E(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = _free_port()
        cls.config = uvicorn.Config(app, host="127.0.0.1", port=cls.port, log_level="error")
        cls.server = uvicorn.Server(cls.config)
        cls.thread = threading.Thread(target=cls.server.run, daemon=True)
        cls.thread.start()
        deadline = time.time() + 10
        while not cls.server.started and time.time() < deadline:
            time.sleep(0.05)

    @classmethod
    def tearDownClass(cls):
        cls.server.should_exit = True
        cls.thread.join(timeout=5)

    def test_browser_e2e_navigation_and_zero_page_errors(self):
        base = f"http://127.0.0.1:{self.port}"
        page_errors: list[str] = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.goto(base, wait_until="domcontentloaded")
            page.wait_for_selector("#grp-connect")

            # Verify Ebooks Storefront loads real catalog rows
            page.evaluate("showWorkspace('ws-ebook-storefront')")
            page.wait_for_selector("#ebooksCatalogTbody tr:nth-child(5)")
            eb_rows = page.locator("#ebooksCatalogTbody tr").count()
            self.assertGreaterEqual(eb_rows, 5)

            # Verify Music Catalog loads real releases
            page.evaluate("showWorkspace('ws-music-catalog')")
            page.wait_for_selector("#cdBabyReleasesBody tr:nth-child(8)")
            mu_rows = page.locator("#cdBabyReleasesBody tr").count()
            self.assertGreaterEqual(mu_rows, 8)

            # Verify Skills Hub & Pluggable Addons render
            page.evaluate("showWorkspace('ws-skills-hub')")
            page.wait_for_selector("#addonsHubGrid .card")
            addon_cards = page.locator("#addonsHubGrid .card").count()
            self.assertGreaterEqual(addon_cards, 3)

            browser.close()
        self.assertEqual(page_errors, [], f"Browser pageerrors detected: {page_errors}")


if __name__ == "__main__":
    unittest.main()
