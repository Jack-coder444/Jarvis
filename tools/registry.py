"""Explicit tool registry with approval gates for consequential actions."""
from __future__ import annotations

import ast
import operator
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    handler: Callable[..., Any]
    requires_approval: bool = False


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}
        self._pending: dict[str, tuple[Tool, dict[str, Any]]] = {}
        self.register("get_current_time", "Return the current UTC time.", self._current_time)
        self.register("calculate", "Safely evaluate basic arithmetic.", self._calculate)

    def register(self, name: str, description: str, handler: Callable[..., Any],
                 requires_approval: bool = False) -> None:
        if not name.isidentifier():
            raise ValueError("Tool names must be valid identifiers")
        self._tools[name] = Tool(name, description, handler, requires_approval)

    def descriptions(self) -> list[dict[str, str]]:
        return [{"name": t.name, "description": t.description}
                for t in self._tools.values()]

    def run(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        tool = self._tools.get(name)
        if not tool:
            raise KeyError(f"Unknown tool: {name}")
        arguments = arguments or {}
        if tool.requires_approval:
            import uuid
            approval_id = str(uuid.uuid4())
            self._pending[approval_id] = (tool, arguments)
            return {"status": "approval_required", "approval_id": approval_id,
                    "tool": name, "arguments": arguments}
        return {"status": "success", "result": tool.handler(**arguments)}

    def pending_approvals(self) -> list[dict[str, Any]]:
        return [
            {"approval_id": approval_id, "tool": tool.name, "arguments": arguments}
            for approval_id, (tool, arguments) in self._pending.items()
        ]

    def approve(self, approval_id: str) -> dict[str, Any]:
        pending = self._pending.pop(approval_id, None)
        if not pending:
            raise KeyError("Approval request not found or already handled")
        tool, arguments = pending
        return {"status": "success", "result": tool.handler(**arguments)}

    def reject(self, approval_id: str) -> bool:
        return self._pending.pop(approval_id, None) is not None

    @staticmethod
    def _current_time() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _calculate(expression: str) -> float | int:
        """Evaluate arithmetic only; no names, calls, attributes, or imports."""
        if len(expression) > 200:
            raise ValueError("Expression is too long")
        operators = {ast.Add: operator.add, ast.Sub: operator.sub,
                     ast.Mult: operator.mul, ast.Div: operator.truediv,
                     ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
                     ast.Pow: operator.pow, ast.USub: operator.neg,
                     ast.UAdd: operator.pos}
        def visit(node):
            if isinstance(node, ast.Expression):
                return visit(node.body)
            if isinstance(node, ast.Constant) and type(node.value) in (int, float):
                return node.value
            if isinstance(node, ast.UnaryOp) and type(node.op) in operators:
                return operators[type(node.op)](visit(node.operand))
            if isinstance(node, ast.BinOp) and type(node.op) in operators:
                left, right = visit(node.left), visit(node.right)
                if isinstance(node.op, ast.Pow) and abs(right) > 8:
                    raise ValueError("Exponent is too large")
                result = operators[type(node.op)](left, right)
                if abs(result) > 10**15:
                    raise ValueError("Result is too large")
                return result
            raise ValueError("Only basic arithmetic is allowed")
        return visit(ast.parse(expression, mode="eval"))
