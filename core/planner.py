"""Lightweight task planning primitives."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from uuid import uuid4


@dataclass
class Plan:
    goal: str
    steps: list[str] = field(default_factory=list)
    status: str = "proposed"
    plan_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return asdict(self)


class Planner:
    """Creates transparent starter plans; execution remains under agent control."""

    def create_plan(self, goal: str) -> Plan:
        goal = goal.strip()
        if not goal:
            raise ValueError("A goal is required")
        steps = [
            "Clarify the desired outcome and constraints.",
            "Break the work into small, verifiable actions.",
            "Complete safe, reversible actions first.",
            "Request approval before consequential external actions.",
            "Verify the result and report what remains."
        ]
        return Plan(goal=goal, steps=steps)
