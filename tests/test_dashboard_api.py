import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from dashboard.app import app
from core.workspace_files import workspace_files


class DashboardApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.original_root = workspace_files.root
        workspace_files.root = Path(self.temp.name)
        workspace_files.root.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        workspace_files.root = self.original_root
        self.temp.cleanup()

    def test_health_and_status_endpoints(self):
        self.assertEqual(self.client.get("/health").status_code, 200)
        status = self.client.get("/api/status")
        self.assertEqual(status.status_code, 200)
        self.assertIn("ai_configured", status.json())

    def test_pwa_assets_are_served(self):
        self.assertEqual(self.client.get("/manifest.webmanifest").status_code, 200)
        self.assertEqual(self.client.get("/sw.js").status_code, 200)
        self.assertEqual(self.client.get("/icon.svg").status_code, 200)

    def test_plan_endpoint_returns_proposed_steps(self):
        response = self.client.post("/api/plan", json={"goal": "Organise my project"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "proposed")
        self.assertTrue(response.json()["steps"])

    def test_safe_calculator_tool_api(self):
        response = self.client.post("/api/tools/run", json={
            "name": "calculate", "arguments": {"expression": "6 * 7"}
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["result"], 42)

    def test_workspace_file_create_read_and_list(self):
        saved = self.client.post("/api/files/write", json={
            "path": "tests/hello.md", "content": "Hello workspace"
        })
        self.assertEqual(saved.status_code, 200)
        read = self.client.get("/api/files/read", params={"path": "tests/hello.md"})
        self.assertEqual(read.status_code, 200)
        self.assertEqual(read.json()["content"], "Hello workspace")
        listing = self.client.get("/api/files", params={"path": "tests"})
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.json()["items"][0]["name"], "hello.md")

    def test_workspace_api_rejects_path_traversal(self):
        response = self.client.get("/api/files/read", params={"path": "../outside.txt"})
        self.assertEqual(response.status_code, 400)

    def test_state_changing_routes_reject_cross_origin_requests(self):
        response = self.client.post(
            "/api/plan",
            json={"goal": "Should be blocked"},
            headers={"Origin": "https://attacker.example"},
        )
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
