import unittest
from unittest.mock import patch

from config import settings
from core.brain import JarvisBrain


class BrainConfigurationTests(unittest.TestCase):
    def test_brain_can_start_without_provider_keys(self):
        with patch.object(settings, "GEMINI_API_KEY", None), patch.object(settings, "GROQ_API_KEY", None):
            brain = JarvisBrain()
            self.assertFalse(brain.is_configured)
            with self.assertRaisesRegex(RuntimeError, "All configured AI providers"):
                brain.respond([{"role": "user", "content": "hello"}])

    def test_brain_reports_configured_provider_clients(self):
        with patch.object(settings, "GEMINI_API_KEY", None), patch.object(settings, "GROQ_API_KEY", "test-key"):
            brain = JarvisBrain()
            self.assertTrue(brain.is_configured)
            self.assertIsNotNone(brain.groq)


if __name__ == "__main__":
    unittest.main()
