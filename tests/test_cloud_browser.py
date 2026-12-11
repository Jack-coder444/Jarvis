import unittest

from core.cloud_browser import CloudBrowser


class CloudBrowserSafetyTests(unittest.TestCase):
    def test_rejects_non_http_schemes(self):
        with self.assertRaises(ValueError):
            CloudBrowser._validate_url("file:///etc/passwd")

    def test_rejects_localhost(self):
        with self.assertRaises(ValueError):
            CloudBrowser._validate_url("http://localhost:8000")

    def test_requires_hostname(self):
        with self.assertRaises(ValueError):
            CloudBrowser._validate_url("https://")


if __name__ == "__main__":
    unittest.main()
