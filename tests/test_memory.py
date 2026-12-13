import tempfile
import unittest
from pathlib import Path

from core.memory import MemoryStore


class MemoryStoreTests(unittest.TestCase):
    def test_messages_persist_and_keep_order(self):
        with tempfile.TemporaryDirectory() as directory:
            store = MemoryStore(Path(directory) / "test.db")
            store.add_message("user", "hello")
            store.add_message("assistant", "hi")
            self.assertEqual(store.recent_messages(), [
                {"role": "user", "content": "hello"},
                {"role": "assistant", "content": "hi"},
            ])

    def test_facts_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            store = MemoryStore(Path(directory) / "test.db")
            store.remember("preference", {"theme": "dark"})
            self.assertEqual(store.recall("preference"), {"theme": "dark"})

    def test_rejects_invalid_role(self):
        with tempfile.TemporaryDirectory() as directory:
            store = MemoryStore(Path(directory) / "test.db")
            with self.assertRaises(ValueError):
                store.add_message("system", "no")


if __name__ == "__main__":
    unittest.main()
