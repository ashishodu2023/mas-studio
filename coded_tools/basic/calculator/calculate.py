"""Evaluate a local arithmetic expression."""

from __future__ import annotations

from typing import Any

from neuro_san.interfaces.coded_tool import CodedTool

from mas_studio.local_tools.expression_calculator import ExpressionCalculator


class Calculate(CodedTool):
    """Evaluate arithmetic on this machine."""

    async def async_invoke(self, args: dict[str, Any], sly_data: dict[str, Any]) -> Any:
        """Evaluate an arithmetic expression.

        :param args: Must include ``expression``.
        :param sly_data: Unused private chat data.
        :return: The numeric result, or an error string.
        """
        del sly_data
        expression = str(args.get("expression", "")).strip()
        try:
            return ExpressionCalculator().evaluate(expression)
        except ValueError as exc:
            return str(exc)
