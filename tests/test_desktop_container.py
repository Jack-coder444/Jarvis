import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class DesktopContainerTests(unittest.TestCase):
    def test_compose_exposes_no_vnc_but_binds_debug_port_to_loopback(self):
        compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        self.assertIn('"6080:6080"', compose)
        self.assertIn('"127.0.0.1:9222:9222"', compose)
        self.assertIn("no-new-privileges:true", compose)

    def test_desktop_container_has_persistent_profile_and_vnc_auth(self):
        compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        start = (ROOT / "desktop" / "start.sh").read_text(encoding="utf-8")
        self.assertIn("jarvis_desktop_profile:/config", compose)
        self.assertIn("x11vnc -storepasswd", start)
        self.assertIn("-rfbauth /config/vnc.pass", start)

    def test_launcher_keeps_password_in_ignored_env_file(self):
        launcher = (ROOT / "scripts" / "start_desktop.sh").read_text(encoding="utf-8")
        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("JARVIS_DESKTOP_PASSWORD", launcher)
        self.assertIn("chmod 600 .env", launcher)
        self.assertIn(".env", gitignore)

    def test_one_command_launcher_starts_dashboard_and_ignores_runtime_state(self):
        launcher = (ROOT / "scripts" / "start_jarvis.sh").read_text(encoding="utf-8")
        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("uvicorn dashboard.app:app", launcher)
        self.assertIn("127.0.0.1:8000/health", launcher)
        self.assertIn(".jarvis/", gitignore)

    def test_browser_controller_supports_localhost_cdp_only(self):
        browser = (ROOT / "core" / "cloud_browser.py").read_text(encoding="utf-8")
        self.assertIn("connect_over_cdp(cdp_url)", browser)
        self.assertIn("visible-cloud-desktop", browser)
        self.assertIn("JARVIS_BROWSER_CDP_URL must use a localhost-only endpoint.", browser)


if __name__ == "__main__":
    unittest.main()
