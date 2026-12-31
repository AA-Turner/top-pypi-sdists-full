"""A hardware reading's name and value as the CLI and MCP say them, from the one list (`generated/hardware_readings.py`)."""

from __future__ import annotations

from typing import Any

from probe.generated.hardware_readings import HARDWARE_READINGS


def get_column(key: str) -> str:
    """A reading as a column of one GPU's, disk's, card's or job's table: `utilization`, `CPU cores`."""
    name = HARDWARE_READINGS[key].short_title
    return name if name[:2].isupper() else name[:1].lower() + name[1:]  # `VRAM` and `CPU cores` keep their capitals


def get_reading_name(key: Any, *, has_part_heading: bool = False) -> str | None:
    """`GPU temperature`, or `Temperature` under a heading that names the GPU; None for a key not in the list."""
    reading = HARDWARE_READINGS.get_reading(str(key))
    if reading is None:
        return None
    return reading.short_title if has_part_heading else reading.title


def format_measurement(key: Any, value: Any) -> str | None:
    """`88 °C`, `14 GiB`; None when the key is not in the list or the value is no number."""
    reading = HARDWARE_READINGS.get_reading(str(key))
    if reading is None or not isinstance(value, (int, float)) or isinstance(value, bool):
        return None
    return reading.format_value(value)
