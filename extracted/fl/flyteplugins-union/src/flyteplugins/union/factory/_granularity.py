"""Partition dimension types: the time granularities, and the window a consumer can ask for.

A dimension is typed as ``str``, ``int``, or one of the granularity markers. ``Daily`` and
``Hourly`` are named by the day or hour, ``Weekly`` by its Monday, ``Monthly`` by its first day.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Callable, Dict, Mapping, Optional, Union

# The SDK's own flooring and parsing, so a factory names a partition exactly as the registry does.
from flyte.artifacts._partitions import floor_time, parse_time


def _next_month(value: datetime) -> datetime:
    year, month = (value.year + 1, 1) if value.month == 12 else (value.year, value.month + 1)
    return value.replace(year=year, month=month)


class _Granularity:
    """Marker for a time dimension.

    ``step`` is the distance between adjacent partitions; ``advance`` moves to the next one
    (months are not a fixed step). ``registry`` is the granularity name the artifact
    registry uses: ``hour``, ``day``, ``week`` or ``month``.
    """

    def __init__(
        self,
        name: str,
        step: Optional[timedelta],
        fmt: str,
        registry: str,
        advance: Optional[Callable[[datetime], datetime]] = None,
    ):
        self.name = name
        self.step = step
        self.fmt = fmt
        self.registry = registry
        self._advance = advance

    def __repr__(self) -> str:
        return f"factory.{self.name}"

    def format(self, value: date | datetime) -> str:
        return self.floor(value).strftime(self.fmt)

    def parse(self, text: str) -> datetime:
        """Any ISO date, ISO hour, or RFC3339 string, floored to this granularity."""
        return self.floor(parse_time(text))

    def floor(self, value: date | datetime) -> datetime:
        """The start of the partition holding ``value``, in UTC (a naive datetime is taken as UTC)."""
        return floor_time(value, self.registry)  # type: ignore[arg-type]

    def advance(self, value: datetime) -> datetime:
        """The next partition after ``value``."""
        if self._advance is not None:
            return self._advance(value)
        assert self.step is not None
        return value + self.step


Daily = _Granularity("Daily", timedelta(days=1), "%Y-%m-%d", "day")


Hourly = _Granularity("Hourly", timedelta(hours=1), "%Y-%m-%dT%H", "hour")


#: Weekly partitions are named by their Monday.
Weekly = _Granularity("Weekly", timedelta(days=7), "%Y-%m-%d", "week")


#: Monthly partitions are named by their first day.
Monthly = _Granularity("Monthly", None, "%Y-%m-%d", "month", advance=_next_month)


_GRANULARITIES = (Daily, Hourly, Weekly, Monthly)


#: A dimension is typed as ``str``, ``int``, or a granularity marker for time.
DimensionType = Union[type, _Granularity]


@dataclass(frozen=True)
class TimeRange:
    """A trailing window, relative to the consumer's own time value, ending at that value."""

    days: int = 0
    hours: int = 0

    @property
    def delta(self) -> timedelta:
        return timedelta(days=self.days, hours=self.hours)

    def to_dict(self) -> Dict[str, int]:
        return {"days": self.days, "hours": self.hours}

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> "TimeRange":
        return cls(days=int(d.get("days", 0)), hours=int(d.get("hours", 0)))
