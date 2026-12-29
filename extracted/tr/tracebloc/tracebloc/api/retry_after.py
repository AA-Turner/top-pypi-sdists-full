"""``Retry-After``, read one way for every answer that carries it: the 429s the
client waits out, check-model's 503 and the two-factor lock
(``tracebloc.auth.two_factor``)."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from http import HTTPStatus
from typing import Any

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


def busy_message(status: int) -> str:
    """What an answer that says "busy, come back later" reads as."""
    return (
        f"The tracebloc service is busy right now (HTTP {status}). "
        "Please retry in a few minutes."
    )


def is_busy_503(response: requests.Response) -> bool:
    """A 503 that says when to come back. ``check-model/`` answers it when its checks
    cannot run right now, e.g. while a machine for them starts. A 503 with no readable
    ``Retry-After`` is not one."""
    return (
        response.status_code == HTTPStatus.SERVICE_UNAVAILABLE
        and retry_after_seconds(response) is not None
    )


def rewind(files: Iterable[Any]) -> None:
    """Put every open file back at its start: a send leaves it at its end, and a
    re-send from there would carry no bytes. Values that are not files are left alone."""
    for handle in files:
        if hasattr(handle, "seek"):
            handle.seek(0)
