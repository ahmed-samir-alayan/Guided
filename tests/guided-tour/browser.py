"""Shared setup: one local server and one headless browser for all tests."""
import functools
import http.server
import os
import threading
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parents[2]
SKILL = REPO / "skills" / "guided-tour"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def use_one_file(page):
    """Same tests, but the page gets the one-file build and no stylesheet of its own."""
    code = (SKILL / "assets" / "guided-tour.one.js").read_text(encoding="utf-8")
    module = f"{code}\nexport const {{ createTour, watchOperation }} = window.GuidedTour;"
    page.route("**/assets/guided-tour.js", lambda route: route.fulfill(body=module, content_type="text/javascript"))
    page.route("**/assets/guided-tour.css", lambda route: route.fulfill(body="", content_type="text/css"))


class BrowserCase(unittest.TestCase):
    path = "tests/guided-tour/fixture.html"
    size = {"width": 1000, "height": 700}

    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(REPO)))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}/"
        cls.play = sync_playwright().start()
        try:
            cls.browser = cls.play.chromium.launch()
        except Exception:
            cls.play.stop()
            cls.server.shutdown()
            cls.server.server_close()
            raise

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.play.stop()
        cls.server.shutdown()
        cls.server.server_close()

    def open(self, path=None, size=None, **options):
        page = self.browser.new_page(viewport=size or self.size, **options)
        self.errors = []
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        if os.environ.get("GUIDED_ONE_FILE"):
            use_one_file(page)
        page.goto(self.base + (path or self.path))
        self.addCleanup(page.close)
        self.page = page
        return page

    def tearDown(self):
        self.assertEqual(getattr(self, "errors", []), [])
