"""JARVIS orchestration: brain, durable memory, planning and safe tools."""
from __future__ import annotations

import json
import re

from config import settings
from core.brain import JarvisBrain
from core.memory import MemoryStore
from core.planner import Planner
from tools.registry import ToolRegistry


class JarvisAgent:
    """Coordinates chat and explicit, transparent memory commands."""

    _REMEMBER = re.compile(r"^remember that (.{1,120}?) is (.{1,1000})[.!]?$", re.I)
    _RECALL = re.compile(r"^(?:what do you remember about|what is) (.{1,120})\??$", re.I)
    _FORGET = re.compile(r"^forget (?:that )?(.{1,120})[.!]?$", re.I)

    def __init__(self, brain=None, memory=None, planner=None, tools=None) -> None:
        self.brain = brain or JarvisBrain()
        self.memory = memory or MemoryStore()
        self.planner = planner or Planner()
        self.tools = tools or ToolRegistry()

    def respond(self, user_text: str) -> str:
        text = user_text.strip()
        if not text:
            return "I'm ready when you are."

        remember_match = self._REMEMBER.match(text)
        if remember_match:
            key, value = remember_match.groups()
            key = key.strip().rstrip(" .?!")
            value = value.strip()
            self.memory.remember(key, value)
            answer = f"I'll remember that {key} is {value}."
            self._save_exchange(text, answer)
            return answer

        forget_match = self._FORGET.match(text)
        if forget_match:
            key = forget_match.group(1).strip().rstrip(" .?!")
            removed = self.memory.forget(key)
            answer = f"I've forgotten {key}." if removed else f"I don't have a saved fact called {key}."
            self._save_exchange(text, answer)
            return answer

        recall_match = self._RECALL.match(text)
        if recall_match:
            key = recall_match.group(1).strip().rstrip(" .?!")
            value = self.memory.recall(key)
            if value is not None:
                answer = f"You told me that {key} is {value}."
                self._save_exchange(text, answer)
                return answer

        if re.match(r"^(?:what time is it|tell me the time|current time)\??$", text, re.I):
            result = self.tools.run("get_current_time")
            answer = "The current time is " + str(result["result"]) + " (UTC)."
            self._save_exchange(text, answer)
            return answer

        calculate_match = re.match(r"^(?:calculate|work out)\s+(.+)$", text, re.I)
        if calculate_match:
            result = self.tools.run("calculate", {"expression": calculate_match.group(1)})
            answer = "The result is " + str(result["result"]) + "."
            self._save_exchange(text, answer)
            return answer

        history = self.memory.recent_messages(limit=18)
        facts = self.memory.all_facts()
        context = ""
        if facts:
            context = "\n\nSaved user facts (use only when relevant): " + str(facts)
        conversation = history + [{"role": "user", "content": text + context}]
        answer = self.brain.respond(conversation)
        self._save_exchange(text, answer)
        return answer

    async def browser_command(self, user_text: str, browser):
        """Execute only explicit, narrowly-scoped browser commands from the user."""
        text = user_text.strip()
        open_match = re.match(r"^open (?:the )?(?:(?:website|url)\s+)?(https?://\S+|[a-z0-9.-]+\.[a-z]{2,}(?:/\S*)?)$", text, re.I)
        click_match = re.match(r"""^click (?:the )?link ["'](.{1,200})["']$""", text, re.I)
        fill_match = re.match(r"""^fill (?:the )?field ["'](.{1,100})["'] with ["'](.*?)["']$""", text, re.I)
        result = None
        if open_match:
            target = open_match.group(1)
            if not target.startswith(("http://", "https://")):
                target = "https://" + target
            result = await browser.open(target)
        elif click_match:
            result = await browser.click_link(click_match.group(1))
        elif fill_match:
            result = await browser.fill_field(fill_match.group(1), fill_match.group(2))
        if result is None:
            return None
        answer = (
            f"Browser action complete: {result.get('title') or 'Page updated'} "
            f"({result.get('url', 'current page')}).\n"
            + str(result.get("text", ""))[:1200]
        )
        self._save_exchange(text, answer)
        return {"answer": answer, "browser": result}

    def _save_exchange(self, user_text: str, answer: str) -> None:
        self.memory.add_message("user", user_text)
        self.memory.add_message("assistant", answer)

    def create_plan(self, goal: str) -> dict:
        plan = self.planner.create_plan(goal)
        if getattr(self.brain, "is_configured", False):
            prompt = (
                "Create a practical plan for the following goal. Do not execute anything. "
                "Return only a JSON object with a 'steps' array containing 3 to 10 concise, "
                "ordered action strings. Include checks and approvals where appropriate. "
                "Goal: " + goal.strip()
            )
            try:
                raw = self.brain.respond([{"role": "user", "content": prompt}])
                parsed = json.loads(raw)
                steps = parsed.get("steps") if isinstance(parsed, dict) else parsed
                if (isinstance(steps, list) and 3 <= len(steps) <= 10
                        and all(isinstance(step, str) and 1 <= len(step.strip()) <= 300 for step in steps)):
                    plan.steps = [step.strip() for step in steps]
            except (ValueError, TypeError, json.JSONDecodeError, RuntimeError):
                # A deterministic starter plan remains available when the provider fails.
                pass
        return plan.to_dict()

    def status(self) -> dict:
        return {
            "name": settings.APP_NAME,
            "provider": self.brain.active_provider,
            "model": self.brain.active_model,
            "ai_configured": self.brain.is_configured,
            "memory": "sqlite",
            "saved_facts": len(self.memory.all_facts()),
            "tools": self.tools.descriptions(),
        }
