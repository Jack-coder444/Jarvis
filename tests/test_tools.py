import unittest
from tools.registry import ToolRegistry


class ToolRegistryTests(unittest.TestCase):
    def test_calculator(self):
        tools = ToolRegistry()
        result = tools.run("calculate", {"expression": "(12 + 8) * 3"})
        self.assertEqual(result["result"], 60)

    def test_calculator_rejects_code(self):
        tools = ToolRegistry()
        with self.assertRaises(ValueError):
            tools.run("calculate", {"expression": "__import__('os').system('whoami')"})


if __name__ == "__main__":
    unittest.main()
