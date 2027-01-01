"""Small readers shared by the spend checks."""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import cast

from botocore.exceptions import ClientError  # pyright: ignore[reportMissingTypeStubs]


def code(exc: ClientError) -> str:
    return cast("dict[str, dict[str, str]]", exc.response).get("Error", {}).get("Code", "an unnamed error")


def number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def iso_time(raw: object, *, assume_utc: bool) -> datetime | None:
    """Parse an ISO 8601 time; a time with no zone is refused unless ``assume_utc``."""
    if not isinstance(raw, str):
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc) if assume_utc else None
    return parsed
