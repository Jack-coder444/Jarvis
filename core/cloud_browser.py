"""A small, isolated, headless browser session for JARVIS.

This is a temporary Codespace-hosted browser, not a persistent VM or full desktop.
Only explicit navigation and read-only inspection are exposed in this first version.
"""
from __future__ import annotations

import asyncio
import base64
import ipaddress
import socket
from urllib.parse import urlparse

from playwright.async_api import Browser, BrowserContext, Page, async_playwright


class CloudBrowser:
    def __init__(self) -> None:
        self._playwright = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None
        self._lock = asyncio.Lock()

    @staticmethod
    def _validate_url(url: str) -> str:
        parsed = urlparse(url.strip())
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("Enter a complete public http:// or https:// URL.")
        host = parsed.hostname.lower()
        if host in {"localhost", "localhost.localdomain"} or host.endswith(".local"):
            raise ValueError("Local and internal network addresses are blocked.")
        try:
            addresses = {item[4][0] for item in socket.getaddrinfo(host, None)}
        except socket.gaierror as exc:
            raise ValueError("The website hostname could not be resolved.") from exc
        for address in addresses:
            ip = ipaddress.ip_address(address)
            if (ip.is_private or ip.is_loopback or ip.is_link_local or
                    ip.is_reserved or ip.is_multicast or ip.is_unspecified):
                raise ValueError("Private and internal network destinations are blocked.")
        return url.strip()

    async def _ensure_started(self) -> None:
        if self._browser and self._browser.is_connected():
            return
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(headless=True)
        self._context = await self._browser.new_context(
            viewport={"width": 1440, "height": 900},
            java_script_enabled=True,
            accept_downloads=False,
        )
        self._page = await self._context.new_page()
        self._page.set_default_timeout(15000)

    async def open(self, url: str) -> dict:
        safe_url = self._validate_url(url)
        async with self._lock:
            await self._ensure_started()
            assert self._page is not None
            response = await self._page.goto(
                safe_url, wait_until="domcontentloaded", timeout=30000
            )
            await self._page.wait_for_timeout(700)
            screenshot = await self._page.screenshot(
                type="jpeg", quality=65, full_page=False
            )
            title = await self._page.title()
            page_url = self._page.url
            text = (await self._page.locator("body").inner_text())[:6000]
            return {
                "ok": True,
                "url": page_url,
                "title": title[:300],
                "status_code": response.status if response else None,
                "text": text,
                "screenshot": base64.b64encode(screenshot).decode("ascii"),
            }

    async def status(self) -> dict:
        if not self._page or self._page.is_closed():
            return {"running": False}
        return {
            "running": True,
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


cloud_browser = CloudBrowser()
