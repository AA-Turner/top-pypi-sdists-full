"""``Retry-After``, read one way for every answer that carries it: the 429s the
client waits out and the two-factor lock (``tracebloc.auth.two_factor``)."""

from __future__ import annotations

from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import requests


def retry_after_seconds(response: requests.Response) -> float | None:
    """``Retry-After`` in seconds, as delay-seconds or an HTTP date; never
    negative. ``None`` when the header is absent or unreadable."""
    raw = response.headers.get("Retry-After")
    if not (isinstance(raw, str) and raw.strip()):
        return None
    raw = raw.strip()
    try:
        return max(0.0, float(raw))
    except ValueError:
        pass
    try:
        when = parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    return max(0.0, (when - datetime.now(UTC)).total_seconds())
