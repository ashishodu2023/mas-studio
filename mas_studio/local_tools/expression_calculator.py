"""Evaluate arithmetic expressions without calling a model or a network."""

from __future__ import annotations

import ast
import operator
from typing import Callable


class ExpressionCalculator:  # pylint: disable=too-few-public-methods
    """Evaluate a small arithmetic expression on this machine."""

    _BINARY: dict[type[ast.operator], Callable[[float, float], float]] = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }
    _UNARY: dict[type[ast.unaryop], Callable[[float], float]] = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    def evaluate(self, expression: str) -> str:
        """Return the numeric result of expression, or raise ValueError."""
        text = expression.strip()
        if not text:
            raise ValueError("An expression is required.")
        if len(text) > 200:
            raise ValueError("The expression is too long.")
        try:
            parsed = ast.parse(text, mode="eval")
        except SyntaxError as exc:
            raise ValueError(f"Could not parse '{expression}'.") from exc
        value = self._eval(parsed.body)
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return str(value)

    def _eval(self, node: ast.AST) -> float:
        """Evaluate one AST node from a restricted arithmetic grammar."""
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.UnaryOp) and type(node.op) in self._UNARY:
            return self._UNARY[type(node.op)](self._eval(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in self._BINARY:
            left = self._eval(node.left)
            right = self._eval(node.right)
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
                raise ValueError("Division by zero is not allowed.")
            if isinstance(node.op, ast.Pow) and (abs(left) > 1_000_000 or abs(right) > 12):
                raise ValueError("The exponent is too large.")
            return float(self._BINARY[type(node.op)](left, right))
        raise ValueError("Only numbers and arithmetic operators are allowed.")
