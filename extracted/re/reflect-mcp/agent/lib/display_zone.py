# @scry.entry
# id: code.display-zone~05b49479
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:time-zone", "time-zone", "scope:dashboard", "dashboard"]
# summary: >
#   The time zone that text built for the current dashboard request is
#   written in. The dashboard's zone middleware sets it from the rtz
#   cookie (or the user's saved zone) for the length of one request; code
#   in agent/lib and agent/dashboard that pre-formats a time for display
#   reads it with stamp() or zone(). Outside a web request (CLI, wakes,
#   tests) it is empty and stamp() writes UTC with a Z. Also: request
#   time zone, contextvar, local time in server text, plan ETA text,
#   alarm since, user zone for lib code, America/Phoenix.
# rationale: >
#   Server-built strings named UTC or a fixed UTC-7 clock because code
#   below the request handlers had no way to learn the reader's zone.
# applies: >
#   formatting a time into a string that a dashboard page or API shows,
#   adding a server-rendered date, bucketing figures by the user's day
# seeded_questions:
#   - "How does server code learn the reader's time zone?"
#   - "format a time in the user's zone on the server"
# @scry.entry.end
"""The reader's time zone for the current dashboard request."""

from __future__ import annotations

import datetime as dt
from contextvars import ContextVar, Token
from zoneinfo import ZoneInfo

_ZONE: ContextVar[str] = ContextVar("reflect_display_zone", default="")


def set_zone(name: str) -> Token:
    """Set the zone for this context. name is a checked IANA name
    (user_zone.valid) or ''. Returns the token for reset()."""
    return _ZONE.set(name or "")


def reset(token: Token) -> None:
    _ZONE.reset(token)


def zone() -> str:
    """The request's IANA zone name, or '' when there is none."""
    return _ZONE.get()


def tz(default: str = "UTC") -> dt.tzinfo:
    """The request's zone as a tzinfo; ``default`` when there is none."""
    return ZoneInfo(_ZONE.get() or default)


def local(when: dt.datetime) -> dt.datetime:
    """An aware datetime (naive is read as UTC) in the request's zone."""
    if when.tzinfo is None:
        when = when.replace(tzinfo=dt.timezone.utc)
    return when.astimezone(tz())


def stamp(value) -> str:
    """A stored UTC time (ISO string or datetime) as text for a reader:
    "Dec 27, 8:44 PM MST" in the request's zone, and
    "2026-12-28 03:44Z" when there is no request zone. A value that is
    no time is returned as it is."""
    when = value
    if not isinstance(when, dt.datetime):
        try:
            when = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return str(value)
    if when.tzinfo is None:
        when = when.replace(tzinfo=dt.timezone.utc)
    if not _ZONE.get():
        return when.astimezone(dt.timezone.utc).strftime("%Y-%m-%d %H:%MZ")
    w = local(when)
    return f"{w:%b} {w.day}, {w.hour % 12 or 12}:{w:%M %p %Z}"
