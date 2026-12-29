"""Report the local date, time, and timezone without a network call."""

from __future__ import annotations

from datetime import datetime


class LocalClock:
    """Read the clock on this machine."""

    def current_time(self) -> str:
        """Return the local date and time with the timezone offset."""
        now = datetime.now().astimezone()
        return now.isoformat(timespec="seconds")

    def current_date(self) -> str:
        """Return the local calendar date."""
        return datetime.now().astimezone().date().isoformat()

    def timezone_name(self) -> str:
        """Return the local timezone name and UTC offset."""
        now = datetime.now().astimezone()
        zone = now.tzname() or "local"
        offset = now.strftime("%z")
        return f"{zone} {offset}".strip()
