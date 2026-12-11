import unittest

from core.planner import Planner


class PlannerTests(unittest.TestCase):
    def test_creates_plan_for_goal(self):
        plan = Planner().create_plan("Organise my week")
        self.assertEqual(plan.goal, "Organise my week")
        self.assertEqual(plan.status, "proposed")
        self.assertGreater(len(plan.steps), 0)

    def test_rejects_empty_goal(self):
        with self.assertRaises(ValueError):
            Planner().create_plan("   ")


if __name__ == "__main__":
    unittest.main()
