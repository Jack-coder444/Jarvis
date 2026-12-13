"""A small, isolated, headless browser session for JARVIS.

This is a temporary Codespace-hosted browser, not a persistent VM or full desktop.
Only explicit navigation and read-only inspection are exposed in this first version.
"""
from __future__ import annotations

import asyncio
import base64
import ipaddress
import os
import socket
from urllib.parse import urlparse


class CloudBrowser:
    def __init__(self) -> None:
        self._playwright = None
        self._browser = None
        self._context = None
        self._page = None
        self._mode = "stopped"
        self._lock = asyncio.Lock()

    @staticmethod
    def _validate_url(url: str) -> str:
        parsed = urlparse(url.strip())
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("Enter a complete public http:// or https:// URL.")
        if parsed.username or parsed.password:
            raise ValueError("URLs containing embedded credentials are blocked.")
        host = parsed.hostname.lower()
        if host in {"localhost", "localhost.localdomain"} or host.endswith(".local"):
            raise ValueError("Local and internal network addresses are blocked.")
        try:
            addresses = {item[4][0] for item in socket.getaddrinfo(host, None)}
        except socket.gaierror as exc:
            raise ValueError("The website hostname could not be resolved.") from exc
        if not addresses:
            raise ValueError("The website hostname did not resolve to a public address.")
        for address in addresses:
            ip = ipaddress.ip_address(address)
            if not ip.is_global:
                raise ValueError("Private and non-public network destinations are blocked.")
        return url.strip()

    async def _ensure_started(self) -> None:
        if self._browser and self._browser.is_connected():
            return
        try:
            from playwright.async_api import async_playwright
        except ImportError as exc:
            raise ImportError("Install Playwright with 'pip install -r requirements.txt' and 'playwright install chromium'.") from exc
        self._playwright = await async_playwright().start()
        cdp_url = os.getenv("JARVIS_BROWSER_CDP_URL", "").strip()
        if cdp_url and not cdp_url.startswith(("http://127.0.0.1:", "http://localhost:")):
            raise ValueError("JARVIS_BROWSER_CDP_URL must use a localhost-only endpoint.")
        if cdp_url:
            try:
                self._browser = await self._playwright.chromium.connect_over_cdp(cdp_url)
                self._context = self._browser.contexts[0] if self._browser.contexts else await self._browser.new_context()
                self._mode = "visible-cloud-desktop"
            except Exception:
                # The desktop may be stopped; keep the assistant browser usable headlessly.
                self._browser = await self._playwright.chromium.launch(headless=True)
                self._context = await self._browser.new_context(
                    viewport={"width": 1440, "height": 900},
                    java_script_enabled=True,
                    accept_downloads=False,
                )
                self._mode = "headless-browser-fallback"
        else:
            self._browser = await self._playwright.chromium.launch(headless=True)
            self._context = await self._browser.new_context(
                viewport={"width": 1440, "height": 900},
                java_script_enabled=True,
                accept_downloads=False,
            )
            self._mode = "headless-browser"

        async def guard_request(route):
            try:
                self._validate_url(route.request.url)
                await route.continue_()
            except Exception:
                await route.abort()

        await self._context.route("**/*", guard_request)
        pages = self._context.pages
        self._page = pages[0] if pages else await self._context.new_page()
        self._page.set_default_timeout(15000)

    async def _snapshot(self, status_code: int | None = None) -> dict:
        screenshot = await self._page.screenshot(type="jpeg", quality=65, full_page=False)
        title = await self._page.title()
        text = (await self._page.locator("body").inner_text())[:6000]
        return {
            "ok": True,
            "mode": self._mode,
            "url": self._page.url,
            "title": title[:300],
            "status_code": status_code,
            "text": text,
            "screenshot": base64.b64encode(screenshot).decode("ascii"),
        }

    async def open(self, url: str) -> dict:
        safe_url = self._validate_url(url)
        async with self._lock:
            await self._ensure_started()
            response = await self._page.goto(
                safe_url, wait_until="domcontentloaded", timeout=30000
            )
            await self._page.wait_for_timeout(700)
            return await self._snapshot(response.status if response else None)

    async def click_link(self, text: str) -> dict:
        label = text.strip()
        if not label or len(label) > 200:
            raise ValueError("Enter the exact visible text of a link (up to 200 characters).")
        if __import__("re").search(r"\b(pay|purchase|checkout|order|delete|remove|submit|transfer|sign in|log out)\b", label, __import__("re").I):
            raise ValueError("This link may trigger a consequential action and is blocked.")
        async with self._lock:
            await self._ensure_started()
            locator = self._page.get_by_role("link", name=label, exact=True).first
            href = await locator.get_attribute("href")
            if not href:
                raise ValueError("Only ordinary HTTP/HTTPS links can be opened.")
            from urllib.parse import urljoin
            self._validate_url(urljoin(self._page.url, href))
            await locator.click(timeout=15000)
            await self._page.wait_for_load_state("domcontentloaded", timeout=15000)
            return await self._snapshot()

    async def fill_field(self, label: str, value: str) -> dict:
        field_label = label.strip()
        if not field_label or len(field_label) > 100 or len(value) > 1000:
            raise ValueError("Provide a field label and a value of at most 1,000 characters.")
        if __import__("re").search(r"\b(password|passcode|card|cvv|security code|ssn|social security|bank|account number|token|secret)\b", field_label, __import__("re").I):
            raise ValueError("Sensitive fields such as passwords and payment details are blocked.")
        async with self._lock:
            await self._ensure_started()
            locator = self._page.get_by_label(field_label, exact=True).first
            tag = await locator.evaluate("(element) => element.tagName.toLowerCase()")
            input_type = (await locator.get_attribute("type") or "text").lower()
            if tag not in {"input", "textarea"} or input_type not in {"text", "search", "url"}:
                raise ValueError("Only labelled text, search and URL fields can be filled.")
            await locator.fill(value)
            return await self._snapshot()


    async def status(self) -> dict:
        if not self._page or self._page.is_closed():
            return {"running": False, "mode": self._mode}
        return {
            "running": True,
            "mode": self._mode,
            "url": self._page.url,
            "title": (await self._page.title())[:300],
        }

    async def close(self) -> None:
        async with self._lock:
            if self._browser:
                await self._browser.close()
            if self._playwright:
                await self._playwright.stop()
            self._playwright = self._browser = self._context = self._page = None
            self._mode = "stopped"


cloud_browser = CloudBrowser()
