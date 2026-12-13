import unittest

from core.agent import JarvisAgent


class FakeMemory:
    def __init__(self):
        self.messages = []
        self.facts = {}

    def recent_messages(self, limit=20):
        return self.messages[-limit:]

    def all_facts(self):
        return self.facts

    def remember(self, key, value):
        self.facts[key] = value

    def recall(self, key, default=None):
        return self.facts.get(key, default)

    def forget(self, key):
        return self.facts.pop(key, None) is not None

    def add_message(self, role, content):
        self.messages.append({"role": role, "content": content})


class AgentToolTests(unittest.TestCase):
    def setUp(self):
        self.agent = JarvisAgent(memory=FakeMemory())

    def test_calculation_command_uses_safe_calculator(self):
        self.assertEqual(self.agent.respond("calculate 12 * (3 + 2)"), "The result is 60.")

    def test_invalid_calculation_is_rejected(self):
        with self.assertRaises((ValueError, SyntaxError)):
            self.agent.respond("calculate __import__('os').system('id')")

    def test_time_command_uses_registered_time_tool(self):
        answer = self.agent.respond("what time is it?")
        self.assertIn("(UTC).", answer)
        self.assertIn("The current time is", answer)


if __name__ == "__main__":
    unittest.main()
