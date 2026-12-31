"""Cells: sizes, percents, spans. What the machine did not send is NO_READING, never 0."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from probe.generated.units import BYTES_PER_GIB, format_byte_rate

from .readings import format_measurement

NO_READING = "no reading"
_GIB = BYTES_PER_GIB


@dataclass(frozen=True)
class Table:
    columns: list[str]
    rows: list[list[Any]]

    def to_dict(self) -> dict[str, Any]:
        return {"columns": self.columns, "rows": self.rows}


def get_number(source: Mapping[str, Any] | None, key: str) -> float | None:
    value = (source or {}).get(key)
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def to_gib(value: float | None) -> int | float | str:
    """Whole GiB (one decimal under 10), rounded down: room said to be there is there."""
    if value is None:
        return NO_READING
    size = value / _GIB
    tenths = math.floor(size * 10) / 10
    return tenths if size < 10 and tenths != int(tenths) else math.floor(size)


def format_gib(value: float | None) -> str:
    size = to_gib(value)
    return size if isinstance(size, str) else f"{size} GiB"


def format_of(used: float | None, limit: float | None) -> str:
    """`58 of 64 GiB`; without a limit `58 GiB`."""
    if used is None or limit is None:
        return format_gib(used)
    return f"{to_gib(used)} of {format_gib(limit)}"


def format_free_gpus(room: Mapping[str, Any]) -> str:
    """`3 of 8`."""
    free = get_number(room, "free_gpu_count")
    return NO_READING if free is None else f"{free} of {room.get('gpu_count')}"


def format_percent(value: float | None, *, is_estimated: bool = False) -> str:
    if value is None:
        return NO_READING
    return f"{value:.0f}%" + (" (estimated)" if is_estimated else "")


def format_reading(value: float | None, key: str) -> str:
    """`88 °C`: a whole number in the reading's unit."""
    return NO_READING if value is None else format_measurement(key, round(value)) or NO_READING


def format_rate(value: float | None) -> str:
    """Bytes a second: `410 MB/s`."""
    return NO_READING if value is None else format_byte_rate(value)


def format_span(seconds: float | None) -> str:
    """`3d 4h`, `2h 5m`, `14m`."""
    if seconds is None:
        return NO_READING
    minutes = int(seconds) // 60
    hours, days = minutes // 60, minutes // 1440
    if days:
        return f"{days}d {hours % 24}h" if hours % 24 else f"{days}d"
    if hours:
        return f"{hours}h {minutes % 60}m" if minutes % 60 else f"{hours}h"
    return f"{minutes}m"


def format_indexes(indexes: Sequence[int]) -> str:
    """`0-3, 6`."""
    parts: list[list[int]] = []
    for index in sorted(indexes):
        if parts and index == parts[-1][-1] + 1:
            parts[-1].append(index)
        else:
            parts.append([index])
    return ", ".join(str(part[0]) if len(part) == 1 else f"{part[0]}-{part[-1]}" for part in parts) or "-"
