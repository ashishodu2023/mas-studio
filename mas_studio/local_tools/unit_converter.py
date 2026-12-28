"""Convert common units without calling a public API."""

from __future__ import annotations

import math


class UnitConverter:  # pylint: disable=too-few-public-methods
    """Convert length, mass, volume, and temperature on this machine."""

    _LENGTH_M = {
        "mm": 0.001,
        "cm": 0.01,
        "m": 1.0,
        "km": 1000.0,
        "in": 0.0254,
        "ft": 0.3048,
        "yd": 0.9144,
        "mi": 1609.344,
    }
    _MASS_KG = {
        "mg": 0.000001,
        "g": 0.001,
        "kg": 1.0,
        "oz": 0.028349523125,
        "lb": 0.45359237,
    }
    _VOLUME_L = {
        "ml": 0.001,
        "l": 1.0,
        "tsp": 0.00492892159375,
        "tbsp": 0.01478676478125,
        "cup": 0.2365882365,
        "pt": 0.473176473,
        "qt": 0.946352946,
        "gal": 3.785411784,
    }

    def convert(self, value: float, from_unit: str, to_unit: str) -> str:
        """Return a converted value, or raise ValueError for an unknown pair."""
        if not math.isfinite(value):
            raise ValueError("The value to convert must be a finite number.")
        source = from_unit.strip().lower()
        target = to_unit.strip().lower()
        if not source or not target:
            raise ValueError("Both from_unit and to_unit are required.")
        if source in self._LENGTH_M and target in self._LENGTH_M:
            result = value * self._LENGTH_M[source] / self._LENGTH_M[target]
        elif source in self._MASS_KG and target in self._MASS_KG:
            result = value * self._MASS_KG[source] / self._MASS_KG[target]
        elif source in self._VOLUME_L and target in self._VOLUME_L:
            result = value * self._VOLUME_L[source] / self._VOLUME_L[target]
        elif source in {"c", "f", "k"} and target in {"c", "f", "k"}:
            result = self._convert_temperature(value, source, target)
        else:
            raise ValueError(f"Cannot convert '{from_unit}' to '{to_unit}'.")
        if not math.isfinite(result):
            raise ValueError("The converted value is not a finite number.")
        return f"{self._format(value)} {source} = {self._format(result)} {target}"

    def _convert_temperature(self, value: float, source: str, target: str) -> float:
        """Convert Celsius, Fahrenheit, and Kelvin."""
        if source == "c":
            celsius = value
        elif source == "f":
            celsius = (value - 32.0) * 5.0 / 9.0
        else:
            celsius = value - 273.15
        if target == "c":
            return celsius
        if target == "f":
            return celsius * 9.0 / 5.0 + 32.0
        return celsius + 273.15

    @staticmethod
    def _format(number: float) -> str:
        """Render a conversion with enough digits for small values."""
        if number == 0:
            return "0"
        rendered = f"{number:.12g}"
        return rendered
