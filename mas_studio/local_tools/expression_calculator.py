"""Evaluate arithmetic expressions without calling a model or a network."""

from __future__ import annotations

import ast
import math
import operator
from typing import Callable

Number = int | float


class ExpressionCalculator:  # pylint: disable=too-few-public-methods
    """Evaluate a small arithmetic expression on this machine."""

    _BINARY: dict[type[ast.operator], Callable[[Number, Number], Number]] = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }
    _UNARY: dict[type[ast.unaryop], Callable[[Number], Number]] = {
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
        try:
            value = self._eval(parsed.body)
        except ZeroDivisionError as exc:
            raise ValueError("Division by zero is not allowed.") from exc
        except OverflowError as exc:
            raise ValueError("The result is too large.") from exc
        except TypeError as exc:
            raise ValueError("The expression could not be evaluated.") from exc
        return self._render(value)

    def _eval(self, node: ast.AST) -> Number:
        """Evaluate one AST node from a restricted arithmetic grammar."""
        if isinstance(node, ast.Constant) and isinstance(node.value, bool):
            raise ValueError("Only numbers and arithmetic operators are allowed.")
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            return node.value
        if isinstance(node, ast.Constant) and isinstance(node.value, float):
            if not math.isfinite(node.value):
                raise ValueError("The result is not a finite number.")
            return node.value
        if isinstance(node, ast.UnaryOp) and type(node.op) in self._UNARY:
            return self._UNARY[type(node.op)](self._eval(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in self._BINARY:
            left = self._eval(node.left)
            right = self._eval(node.right)
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
                raise ValueError("Division by zero is not allowed.")
            if isinstance(node.op, ast.Pow) and (abs(left) > 1_000_000 or abs(right) > 12):
                raise ValueError("The exponent is too large.")
            try:
                result = self._BINARY[type(node.op)](left, right)
            except ZeroDivisionError as exc:
                raise ValueError("Division by zero is not allowed.") from exc
            except OverflowError as exc:
                raise ValueError("The result is too large.") from exc
            except TypeError as exc:
                raise ValueError("The expression could not be evaluated.") from exc
            return self._checked(result)
        raise ValueError("Only numbers and arithmetic operators are allowed.")

    def _checked(self, value: object) -> Number:
        """Reject a non-real, non-finite, or oversized result."""
        if isinstance(value, (bool, complex)):
            raise ValueError("The result is not a real number.")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("The result is not a finite number.")
        if isinstance(value, int) and value.bit_length() > 256:
            raise ValueError("The result is too large.")
        if isinstance(value, (int, float)):
            return value
        raise ValueError("The result is not a real number.")

    def _render(self, value: Number) -> str:
        """Render a finite calculator result."""
        checked = self._checked(value)
        if isinstance(checked, float) and checked.is_integer():
            return str(int(checked))
        return str(checked)
