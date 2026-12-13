import unittest

from core.agent import JarvisAgent


class FakeMemory:
    def __init__(self):
        self.messages = []

    def recent_messages(self, limit=20):
        return self.messages[-limit:]

    def all_facts(self):
        return {}

    def add_message(self, role, content):
        self.messages.append({"role": role, "content": content})


class FakeBrowser:
    async def open(self, url):
        return {"title": "Example", "url": url, "text": "Example page text", "screenshot": ""}

    async def click_link(self, text):
        return {"title": "Next page", "url": "https://example.com/next", "text": text, "screenshot": ""}

    async def fill_field(self, label, value):
        return {"title": "Search page", "url": "https://example.com", "text": label + "=" + value, "screenshot": ""}


class AgentBrowserCommandTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.memory = FakeMemory()
        self.agent = JarvisAgent(memory=self.memory)
        self.browser = FakeBrowser()

    async def test_open_website_command_uses_browser(self):
        result = await self.agent.browser_command("open website https://example.com", self.browser)
        self.assertEqual(result["browser"]["url"], "https://example.com")
        self.assertIn("Browser action complete", result["answer"])

    async def test_domain_without_scheme_is_opened_over_https(self):
        result = await self.agent.browser_command("open youtube.com", self.browser)
        self.assertEqual(result["browser"]["url"], "https://youtube.com")

    async def test_click_link_command_uses_browser(self):
        result = await self.agent.browser_command('click link "Documentation"', self.browser)
        self.assertEqual(result["browser"]["title"], "Next page")

    async def test_fill_field_command_uses_browser(self):
        result = await self.agent.browser_command('fill field "Search" with "JARVIS"', self.browser)
        self.assertIn("Search=JARVIS", result["browser"]["text"])

    async def test_regular_chat_is_not_treated_as_browser_command(self):
        self.assertIsNone(await self.agent.browser_command("Tell me a joke", self.browser))


if __name__ == "__main__":
    unittest.main()
