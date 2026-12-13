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

    def test_live_api_uses_documented_v1beta_audio_input(self):
        self.assertIn('http_options={"api_version": "v1beta"}', self.source)
        self.assertIn('audio=types.Blob(data=audio, mime_type="audio/pcm;rate=16000")', self.source)
        self.assertNotIn('media=types.Blob(data=audio, mime_type="audio/pcm;rate=16000")', self.source)

    def test_voice_status_and_websocket_routes_exist(self):
        self.assertIn('@app.get("/api/voice/status")', self.source)
        self.assertIn('@app.get("/api/voice/live")', self.source)
        self.assertIn('@app.websocket("/api/voice/live")', self.source)
        self.assertIn('@app.websocket("/api/voice/live/")', self.source)

    def test_desktop_window_manager_and_workspace_file_ui_exist(self):
        self.assertIn('id="filesWindow"', self.source)
        self.assertIn("function launchWindow", self.source)
        self.assertIn("function installWindowControls", self.source)
        self.assertIn("function saveWorkspaceFile", self.source)

    def test_state_changing_api_and_voice_frames_have_basic_guards(self):
        self.assertIn("protect_state_changing_requests", self.source)
        self.assertIn("Cross-origin state changes are blocked.", self.source)
        self.assertIn("websocket.close(code=1008)", self.source)
        self.assertIn("base64.b64decode(encoded, validate=True)", self.source)
        self.assertIn("len(audio) > 128000", self.source)

    def test_desktop_settings_support_themes_and_reduced_motion(self):
        self.assertIn('id="settingsWindow"', self.source)
        self.assertIn("function setDesktopTheme(theme)", self.source)
        self.assertIn("function setDesktopMotion(mode)", self.source)
        self.assertIn("jarvis-theme", self.source)
        self.assertIn("data-motion=\"reduced\"", self.source)

    def test_task_planner_app_is_available_in_desktop(self):
        self.assertIn('id="planWindow"', self.source)
        self.assertIn("function createPlan()", self.source)
        self.assertIn("launchWindow('planWindow')", self.source)
        self.assertIn("fetch('/api/plan'", self.source)

    def test_pending_approval_inbox_is_available(self):
        self.assertIn('@app.get("/api/tools/pending")', self.source)
        self.assertIn('id="approvalsWindow"', self.source)
        self.assertIn("function loadApprovals()", self.source)
        self.assertIn("function decideApproval(id,action)", self.source)

    def test_safe_tool_and_approval_api_routes_exist(self):
        self.assertIn('@app.get("/api/tools")', self.source)
        self.assertIn('@app.post("/api/tools/run")', self.source)
        self.assertIn('@app.post("/api/tools/approve")', self.source)
        self.assertIn('@app.post("/api/tools/reject")', self.source)

    def test_safe_browser_interaction_routes_exist(self):
        self.assertIn('@app.post("/api/browser/click-link")', self.source)
        self.assertIn('@app.post("/api/browser/fill-field")', self.source)
        self.assertIn("function clickBrowserLink()", self.source)
        self.assertIn("function fillBrowserField()", self.source)

    def test_workspace_file_api_routes_exist(self):
        self.assertIn('@app.get("/api/files")', self.source)
        self.assertIn('@app.get("/api/files/read")', self.source)
        self.assertIn('@app.post("/api/files/write")', self.source)

    def test_chat_handler_is_async_for_fetch_requests(self):
        self.assertIn("async function sendChat()", self.source)
        self.assertNotIn("function sendChat(){const message=$('message').value.trim();if(!message)return;$('chatStatus').textContent='Processing…';$('answer').textContent='';try{const r=await fetch", self.source)

    def test_browser_voice_fallback_and_desktop_dock_exist(self):
        self.assertIn("function startBrowserVoice", self.source)
        self.assertIn("SpeechRecognition", self.source)
        self.assertIn('id="desktopDock"', self.source)
        self.assertIn("function openWorkspace", self.source)


if __name__ == "__main__":
    unittest.main()
