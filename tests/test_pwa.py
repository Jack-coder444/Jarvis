import ast
import unittest
from pathlib import Path


APP_SOURCE = Path(__file__).resolve().parents[1] / "dashboard" / "app.py"


class ProgressiveWebAppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = APP_SOURCE.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)

    def test_dashboard_exposes_manifest_service_worker_and_icon(self):
        self.assertIn('@app.get("/manifest.webmanifest")', self.source)
        self.assertIn('@app.get("/sw.js")', self.source)
        self.assertIn('@app.get("/icon.svg")', self.source)

    def test_install_metadata_and_service_worker_registration_exist(self):
        self.assertIn('"display": "standalone"', self.source)
        self.assertIn('"name": "JARVIS CORE"', self.source)
        self.assertIn("navigator.serviceWorker.register('/sw.js')", self.source)

    def test_service_worker_never_caches_api_responses(self):
        self.assertIn('url.pathname.startsWith("/api/")', self.source)
        self.assertIn('request.method !== "GET"', self.source)


if __name__ == "__main__":
    unittest.main()
