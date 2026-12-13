import unittest

from core.cloud_browser import CloudBrowser


class CloudBrowserSafetyTests(unittest.TestCase):
    def test_rejects_non_http_schemes(self):
        with self.assertRaises(ValueError):
            CloudBrowser._validate_url("file:///etc/passwd")

    def test_rejects_localhost(self):
        with self.assertRaises(ValueError):
            CloudBrowser._validate_url("http://localhost:8000")

    def test_rejects_loopback_ip(self):
        with self.assertRaises(ValueError):
            CloudBrowser._validate_url("http://127.0.0.1:8000")

    def test_rejects_shared_non_public_address_space(self):
        from unittest.mock import patch
        records = [(2, 1, 6, "", ("100.100.100.200", 0))]
        with patch("core.cloud_browser.socket.getaddrinfo", return_value=records):
            with self.assertRaises(ValueError):
                CloudBrowser._validate_url("http://metadata.example")

    def test_rejects_hostname_without_resolved_addresses(self):
        from unittest.mock import patch
        with patch("core.cloud_browser.socket.getaddrinfo", return_value=[]):
            with self.assertRaises(ValueError):
                CloudBrowser._validate_url("http://empty-dns.example")

    def test_rejects_embedded_credentials(self):
        with self.assertRaises(ValueError):
            CloudBrowser._validate_url("https://user:password@example.com")

    def test_blocks_consequential_link_labels(self):
        import asyncio
        from core.cloud_browser import CloudBrowser
        browser = CloudBrowser()
        with self.assertRaises(ValueError):
            asyncio.run(browser.click_link("Checkout"))

    def test_blocks_password_and_payment_fields(self):
        import asyncio
        from core.cloud_browser import CloudBrowser
        browser = CloudBrowser()
        with self.assertRaises(ValueError):
            asyncio.run(browser.fill_field("Password", "secret"))
        with self.assertRaises(ValueError):
            asyncio.run(browser.fill_field("Card number", "1234"))

    def test_supports_visible_desktop_cdp_connection(self):
        from pathlib import Path
        source = Path(__file__).resolve().parents[1] / "core" / "cloud_browser.py"
        content = source.read_text(encoding="utf-8")
        self.assertIn("connect_over_cdp(cdp_url)", content)
        self.assertIn("visible-cloud-desktop", content)

    def test_requires_hostname(self):
        with self.assertRaises(ValueError):
            CloudBrowser._validate_url("https://")


if __name__ == "__main__":
    unittest.main()
