import ast
import unittest
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[1] / "dashboard" / "app.py"


class DesktopShellTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SOURCE.read_text(encoding="utf-8")
        ast.parse(cls.source)

    def test_start_menu_and_application_launcher_exist(self):
        self.assertIn('id="startMenu"', self.source)
        self.assertIn("function toggleStartMenu()", self.source)
        self.assertIn("function launchWindow(id,button)", self.source)

    def test_windows_can_be_minimised_closed_and_dragged(self):
        self.assertIn("function installWindowControls()", self.source)
        self.assertIn("is-minimized", self.source)
        self.assertIn("pointermove", self.source)
        self.assertIn("Minimise window", self.source)
        self.assertIn("Close window", self.source)

    def test_desktop_has_mobile_layout_and_keyboard_shortcut(self):
        self.assertIn("@media(max-width:700px)", self.source)
        self.assertIn("e.key.toLowerCase()==='k'", self.source)
        self.assertIn("JARVIS APPLICATIONS", self.source)


if __name__ == "__main__":
    unittest.main()
