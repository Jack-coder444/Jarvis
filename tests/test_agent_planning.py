import unittest

from core.agent import JarvisAgent
from core.planner import Planner


class FakeBrain:
    is_configured = True
    active_provider = None
    active_model = None

    def __init__(self, response):
        self.response = response

    def respond(self, conversation):
        return self.response


class AgentPlanningTests(unittest.TestCase):
    def test_uses_valid_ai_plan_steps(self):
        brain = FakeBrain('{"steps":["Define the outcome","Complete the work","Verify the result"]}')
        agent = JarvisAgent(brain=brain, planner=Planner())
        plan = agent.create_plan("Build a project")
        self.assertEqual(plan["steps"], ["Define the outcome", "Complete the work", "Verify the result"])
        self.assertEqual(plan["status"], "proposed")

    def test_invalid_ai_plan_falls_back_to_starter_plan(self):
        brain = FakeBrain("This is not JSON")
        agent = JarvisAgent(brain=brain, planner=Planner())
        plan = agent.create_plan("Build a project")
        self.assertGreaterEqual(len(plan["steps"]), 3)
        self.assertIn("Clarify the desired outcome", plan["steps"][0])

    def test_unconfigured_brain_uses_starter_plan(self):
        class OfflineBrain:
            is_configured = False
        agent = JarvisAgent(brain=OfflineBrain(), planner=Planner())
        plan = agent.create_plan("Organise files")
        self.assertEqual(plan["status"], "proposed")
        self.assertEqual(len(plan["steps"]), 5)


if __name__ == "__main__":
    unittest.main()
