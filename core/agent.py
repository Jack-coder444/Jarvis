"""JARVIS orchestration: brain, durable memory, planning and safe tools."""
from __future__ import annotations

from config import settings
from core.brain import JarvisBrain
from core.memory import MemoryStore
from core.planner import Planner
from tools.registry import ToolRegistry


class JarvisAgent:
    def __init__(self, brain=None, memory=None, planner=None, tools=None) -> None:
        self.brain = brain or JarvisBrain()
        self.memory = memory or MemoryStore()
        self.planner = planner or Planner()
        self.tools = tools or ToolRegistry()

    def respond(self, user_text: str) -> str:
        text = user_text.strip()
        if not text:
            return "I'm ready when you are."
        history = self.memory.recent_messages(limit=18)
        facts = self.memory.all_facts()
        context = ""
        if facts:
            context = "\n\nUser-approved remembered facts (use only when relevant): " + str(facts)
        conversation = history + [{"role": "user", "content": text + context}]
        answer = self.brain.respond(conversation)
        self.memory.add_message("user", text)
        self.memory.add_message("assistant", answer)
        return answer

    def create_plan(self, goal: str) -> dict:
        return self.planner.create_plan(goal).to_dict()

    def status(self) -> dict:
        return {
            "name": settings.APP_NAME,
            "provider": self.brain.active_provider,
            "memory": "sqlite",
            "tools": self.tools.descriptions(),
        }
