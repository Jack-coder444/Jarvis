import tempfile
import unittest
from pathlib import Path

from core.agent import JarvisAgent
from core.memory import MemoryStore


class FakeBrain:
    active_provider = "test"
    active_model = "test-model"

    def respond(self, conversation):
        return "fake response"


class AgentMemoryTests(unittest.TestCase):
    def test_remembered_fact_is_available_after_agent_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "memory.db"
            first = JarvisAgent(brain=FakeBrain(), memory=MemoryStore(path))
            response = first.respond("Remember that my favourite colour is blue.")
            self.assertIn("I'll remember", response)

            second = JarvisAgent(brain=FakeBrain(), memory=MemoryStore(path))
            response = second.respond("What is my favourite colour?")
            self.assertIn("blue", response)

    def test_forget_removes_saved_fact(self):
        with tempfile.TemporaryDirectory() as directory:
            store = MemoryStore(Path(directory) / "memory.db")
            agent = JarvisAgent(brain=FakeBrain(), memory=store)
            agent.respond("Remember that my favourite colour is blue.")
            response = agent.respond("Forget my favourite colour.")
            self.assertIn("forgotten", response.lower())
            self.assertIsNone(store.recall("my favourite colour"))


if __name__ == "__main__":
    unittest.main()
