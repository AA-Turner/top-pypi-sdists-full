"""Search time-bound sugar, shared by the CLI and the library read client.

A search lower/upper bound may be written three ways: an ISO 8601 timestamp, a
bare date (``YYYY-MM-DD``), or a duration back from now (``30d``, ``2w``,
``12h``, ``90m``). Both surfaces resolve it the same way here, so ``--since 30d``
on the command line and ``since="30d"`` in the library mean one thing. The sugar
lives at the client edge rather than on the wire, so the API stays timestamp-only
— one grammar for every client, resolved once at the edge that knows what "now"
means to the user.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

_RELATIVE_TIME = re.compile(r"^(\d+)([mhdw])$")
_BARE_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_RELATIVE_UNITS = {
    "m": "minutes",
    "h": "hours",
    "d": "days",
    "w": "weeks",
}


def resolve_search_time(value: str, *, end_of_day: bool = False) -> str:
    """Resolve a search bound to an ISO 8601 timestamp.

    A duration (``30d``, ``2w``, ``12h``, ``90m``) means that far back from now;
    a bare date (``YYYY-MM-DD``) resolves to that whole day in UTC — start of day
    normally, end of day (``23:59:59Z``) when ``end_of_day`` is set, so an upper
    bound of ``2026-07-15`` includes all of the 15th; anything else passes through
    for the server to parse.
    """
    text = value.strip()
    if _BARE_DATE.match(text):
        return f"{text}T23:59:59Z" if end_of_day else f"{text}T00:00:00Z"
    m = _RELATIVE_TIME.match(text)
    if not m:
        return value
    amount, unit = int(m.group(1)), m.group(2)
    when = datetime.now(timezone.utc) - timedelta(**{_RELATIVE_UNITS[unit]: amount})
    return when.replace(microsecond=0).isoformat().replace("+00:00", "Z")
