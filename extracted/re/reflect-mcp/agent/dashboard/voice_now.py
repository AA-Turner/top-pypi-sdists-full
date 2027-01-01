# @scry.entry
# id: code.voice-now-tool~b142549a
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:voice-tools"
#   - "voice-tools"
#   - "now-tool"
#   - "topic:time"
#   - "time"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   The Overseer's `now` tool: returns the current date and time in the
#   originator's zone (the user's saved rtz zone, America/Phoenix when
#   none is saved) plus UTC, the weekday and an ISO form, in one short
#   answer. The Overseer is told the time only when a call connects, so
#   during a long call, or on a fresh call with no earlier rows, it has no
#   current time; it calls `now` before answering anything that depends on
#   the date, the time or how long ago something happened. Also: now tool,
#   current time tool, what time is it, current date, Overseer clock,
#   America/Phoenix, GMT-7, UTC, weekday, ISO time, voice_now.py,
#   stale connect note, how long ago.
# rationale: >
#   context_note() states the time once, at connect, and only when earlier
#   rows exist, so the Overseer could not answer "what time is it" or "how
#   long ago did that wake start" correctly. A tool gives it the real time
#   whenever it needs it, on every provider.
# applies: >
#   adding a time-aware answer to the Overseer, changing the zone the
#   Overseer speaks times in, registering a tool on a voice provider,
#   debugging a wrong time the Overseer said
# seeded_questions:
#   - "How does the Overseer know the current time?"
#   - "What does the now tool return?"
#   - "Which zone does the now tool use?"
#   - "voice now tool current date time"
# @scry.entry.end
"""The Overseer's ``now`` tool: the current date and time.

One function, ``answer``, used by every path that runs the tool: the
webhook route a voice provider calls, the page route a call without
server tools uses (Gemini Live), and the typed-chat path.
"""
from __future__ import annotations

import datetime
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo

from agent.dashboard import user_zone

# The originator's zone, used when no zone is saved for the user.
DEFAULT_ZONE = "America/Phoenix"


def zone_for(zone: Optional[str]) -> str:
    """``zone`` when it names a zone this server knows, else the
    originator's zone (America/Phoenix)."""
    return user_zone.valid(zone) or DEFAULT_ZONE


def answer(zone: Optional[str] = None,
           now: Optional[datetime.datetime] = None) -> dict:
    """What ``now`` returns: {text, local, utc, weekday, iso, zone}.

    ``text`` is the sentence the Overseer can say. ``iso`` is the local
    time with its offset, to the second. ``now`` is for tests.
    """
    name = zone_for(zone)
    at = now or datetime.datetime.now(datetime.timezone.utc)
    if at.tzinfo is None:
        at = at.replace(tzinfo=datetime.timezone.utc)
    utc = at.astimezone(datetime.timezone.utc)
    local = at.astimezone(ZoneInfo(name))
    offset = local.strftime("%z")
    offset = f"{offset[:3]}:{offset[3:]}"
    weekday = local.strftime("%A")
    clock = local.strftime("%I:%M %p").lstrip("0")
    date = f"{local.strftime('%B')} {local.day}, {local.year}"
    return {
        "text": (f"It is {clock} on {weekday}, {date}, in {name} "
                 f"(UTC{offset}). UTC is {utc.strftime('%Y-%m-%d %H:%M')}."),
        "local": local.strftime("%Y-%m-%d %H:%M"),
        "utc": utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "weekday": weekday,
        "iso": local.isoformat(timespec="seconds"),
        "zone": name,
    }


def for_user(root: Path, user: str, cookie: Optional[str] = None,
             now: Optional[datetime.datetime] = None) -> dict:
    """``answer`` in the user's zone: the zone the rtz ``cookie`` names
    when there is one, else the zone last saved for ``user``, else
    America/Phoenix."""
    path = user_zone.state_path(root)
    zone, source = (user_zone.resolve(cookie, path, user) if cookie
                    else user_zone.zone_for_user(path, user))
    return answer(None if source == "utc" else zone, now)
