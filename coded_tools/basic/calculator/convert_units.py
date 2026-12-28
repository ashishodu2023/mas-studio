"""Convert units with a local conversion table."""

from __future__ import annotations

from typing import Any

from neuro_san.interfaces.coded_tool import CodedTool

from mas_studio.local_tools.unit_converter import UnitConverter


class ConvertUnits(CodedTool):
    """Convert common units on this machine."""

    async def async_invoke(self, args: dict[str, Any], sly_data: dict[str, Any]) -> Any:
        """Convert a numeric value from one unit to another.

        :param args: Must include ``value``, ``from_unit``, and ``to_unit``.
        :param sly_data: Unused private chat data.
        :return: The converted value, or an error string.
        """
        del sly_data
        raw_value = args.get("value", "")
        from_unit = str(args.get("from_unit", "")).strip()
        to_unit = str(args.get("to_unit", "")).strip()
        try:
            value = float(raw_value)
            return UnitConverter().convert(value, from_unit, to_unit)
        except (TypeError, ValueError) as exc:
            return str(exc)
