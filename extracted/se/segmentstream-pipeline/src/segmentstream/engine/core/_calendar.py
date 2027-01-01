"""The daily partition calendar of an asset."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


@dataclass(frozen=True, slots=True)
class DailyCalendar:
    """Completed calendar days from ``start`` up to the exclusive ``end`` in ``timezone``.

    A day ``D`` is available once ``D + 1`` has begun in the calendar's timezone, shifted by
    ``end_offset`` days (``0`` is yesterday; ``1`` admits today). Keys are ``YYYY-MM-DD``.
    """

    start: date
    end: date | None = None
    timezone: str = "UTC"
    end_offset: int = 0

    def __post_init__(self) -> None:
        if type(self.start) is not date or (self.end is not None and type(self.end) is not date):
            raise ValueError("Calendar dates must be dates.")
        if self.end is not None and self.end <= self.start:
            raise ValueError("Calendar end must be after its start (and is exclusive).")
        if type(self.end_offset) is not int or not -366 <= self.end_offset <= 366:
            raise ValueError("Calendar end offset must be an integer within a year.")
        if not isinstance(self.timezone, str):
            raise ValueError("Calendar timezone must be a string.")
        try:
            ZoneInfo(self.timezone)
        except (ZoneInfoNotFoundError, ValueError) as error:
            raise ValueError(f"Unknown timezone {self.timezone!r}.") from error

    @property
    def grid(self) -> tuple[str, int]:
        """What two calendars must share for same-day dependencies."""
        return (self.timezone, self.end_offset)

    def covers(self, other: DailyCalendar) -> bool:
        """Whether every day of ``other`` is a day of this calendar."""
        if self.start > other.start:
            return False
        return self.end is None or (other.end is not None and other.end <= self.end)

    def last_available(self, now: datetime) -> date | None:
        """The newest available day at ``now``, or ``None`` when none is."""
        if now.tzinfo is None:
            raise ValueError("now must be timezone-aware.")
        today = now.astimezone(ZoneInfo(self.timezone)).date()
        last = today - timedelta(days=1) + timedelta(days=self.end_offset)
        if self.end is not None:
            last = min(last, self.end - timedelta(days=1))
        return last if last >= self.start else None

    def keys(self, first: date, last: date, now: datetime) -> tuple[str, ...]:
        """Keys of the days in ``[first, last]`` that the calendar has at ``now``, ascending."""
        available = self.last_available(now)
        if available is None:
            return ()
        lower = max(first, self.start)
        upper = min(last, available)
        if upper < lower:
            return ()
        return tuple(
            (lower + timedelta(days=offset)).isoformat()
            for offset in range((upper - lower).days + 1)
        )

    def latest(self, count: int, now: datetime) -> tuple[date, date] | None:
        """The newest ``count`` available days as an inclusive ``(first, last)`` range."""
        if type(count) is not int or count < 1:
            raise ValueError("count must be a positive integer.")
        last = self.last_available(now)
        if last is None:
            return None
        return (max(self.start, last - timedelta(days=count - 1)), last)

    def to_dict(self) -> dict[str, object]:
        value: dict[str, object] = {
            "type": "daily",
            "startDate": self.start.isoformat(),
            "timezone": self.timezone,
            "endOffset": self.end_offset,
        }
        if self.end is not None:
            value["endDate"] = self.end.isoformat()
        return value

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> DailyCalendar:
        """Reads the manifest's daily partitioning shape; raises ``ValueError`` if malformed."""
        end = value.get("endDate")
        timezone = value.get("timezone", "UTC")
        offset = value.get("endOffset", 0)
        if not isinstance(timezone, str) or type(offset) is not int:
            raise ValueError("Invalid daily calendar.")
        return cls(
            _date(value.get("startDate")),
            None if end is None else _date(end),
            timezone,
            offset,
        )


def _date(value: object) -> date:
    if not isinstance(value, str):
        raise ValueError("Calendar dates must be YYYY-MM-DD strings.")
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Calendar dates must be YYYY-MM-DD strings.")
    return parsed
