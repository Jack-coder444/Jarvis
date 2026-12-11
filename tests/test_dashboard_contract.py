import ast
import unittest
from pathlib import Path


APP_SOURCE = Path(__file__).resolve().parents[1] / "dashboard" / "app.py"


class DashboardContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = APP_SOURCE.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)

    def test_dashboard_module_is_valid_python(self):
        self.assertIsNotNone(self.tree)

    def test_voice_status_and_websocket_routes_exist(self):
        self.assertIn('@app.get("/api/voice/status")', self.source)
        self.assertIn('@app.get("/api/voice/live")', self.source)
        self.assertIn('@app.websocket("/api/voice/live")', self.source)
        self.assertIn('@app.websocket("/api/voice/live/")', self.source)

    def test_browser_voice_fallback_and_desktop_dock_exist(self):
        self.assertIn("function startBrowserVoice", self.source)
        self.assertIn("SpeechRecognition", self.source)
        self.assertIn('id="desktopDock"', self.source)
        self.assertIn("function openWorkspace", self.source)


if __name__ == "__main__":
    unittest.main()
