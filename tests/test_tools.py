import unittest
from tools.registry import ToolRegistry


class ToolRegistryTests(unittest.TestCase):
    def test_calculator(self):
        tools = ToolRegistry()
        result = tools.run("calculate", {"expression": "(12 + 8) * 3"})
        self.assertEqual(result["result"], 60)

    def test_consequential_tool_waits_for_approval(self):
        tools = ToolRegistry()
        calls = []
        tools.register("send_message", "Send a message.", lambda text: calls.append(text), requires_approval=True)
        result = tools.run("send_message", {"text": "hello"})
        self.assertEqual(result["status"], "approval_required")
        self.assertEqual(calls, [])
        approved = tools.approve(result["approval_id"])
        self.assertEqual(approved["status"], "success")
        self.assertEqual(calls, ["hello"])

    def test_pending_approvals_are_listed_for_review(self):
        tools = ToolRegistry()
        tools.register("send_message", "Send a message.", lambda text: text, requires_approval=True)
        pending = tools.run("send_message", {"text": "hello"})
        listed = tools.pending_approvals()
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["approval_id"], pending["approval_id"])
        self.assertEqual(listed[0]["tool"], "send_message")

    def test_rejected_approval_never_runs_handler(self):
        tools = ToolRegistry()
        calls = []
        tools.register("delete_record", "Delete a record.", lambda: calls.append("deleted"), requires_approval=True)
        result = tools.run("delete_record")
        self.assertTrue(tools.reject(result["approval_id"]))
        self.assertEqual(calls, [])
        with self.assertRaises(KeyError):
            tools.approve(result["approval_id"])

    def test_calculator_rejects_code(self):
        tools = ToolRegistry()
        with self.assertRaises(ValueError):
            tools.run("calculate", {"expression": "__import__('os').system('whoami')"})


if __name__ == "__main__":
    unittest.main()
