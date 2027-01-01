# @scry.entry
# id: code.voice-claude-limits~9ed07214
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:voice", "voice", "topic:voice-tools", "voice-tools",
#        "topic:subscription", "subscription", "claude-limits",
#        "scope:dashboard", "dashboard", "page-action-language", "U14"]
# summary: >
#   The Overseer's claude_limits tool (U14 of the page action language
#   audit): a read-only answer to "how much of my weekly limit have I
#   used" and "when does the limit reset". It reads the same reading as
#   GET /api/v1/claude-limits (agent.lib.subscription_capacity
#   .current_reading) and returns the figures as percents, the reset
#   times in the user's zone, and a sentence the Overseer can say. One
#   function, answer, serves the webhook route, the page route and the
#   typed-chat path. Also: claude_limits tool, weekly limit voice,
#   how much of my weekly limit have I used, subscription limit read
#   tool, extra usage voice, five-hour window, limit reset time,
#   voice_claude_limits.
# rationale: >
#   The Settings page shows the subscription's limits only as a block of
#   numbers; an originator on a call asks about them in words and had no
#   tool that reads them (page-actions audit J1, unit U14).
# applies: >
#   changing what the Overseer says about the Claude subscription
#   limits, adding a figure to the claude_limits tool, debugging a stale
#   or missing limit answer on a call
# seeded_questions:
#   - "How does the Overseer answer a question about the weekly limit?"
#   - "What does the claude_limits voice tool return?"
#   - "claude_limits tool stale reading"
# implements: ["audit.dashboard-page-actions~458016a0#U14"]
# @scry.entry.end
"""The Overseer's ``claude_limits`` tool: the subscription's limit state.

Read only. The data is ``subscription_capacity.current_reading``, the
same call behind ``GET /api/v1/claude-limits``; the tool skips the HTTP
hop because the route needs a dashboard login and the tool runs inside
the server.
"""
from __future__ import annotations

import datetime
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo

from agent.dashboard import user_zone, voice_now
from agent.lib import subscription_capacity as sc


def _percent(fraction) -> Optional[int]:
    """A 0 to 1 utilization as a whole percent, None when unknown."""
    return None if fraction is None else round(float(fraction) * 100)


def _local(iso: Optional[str], zone: str) -> Optional[str]:
    """An ISO UTC time as 'Friday 11:00 AM' in ``zone``, None if absent."""
    if not iso:
        return None
    try:
        at = datetime.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None
    if at.tzinfo is None:
        at = at.replace(tzinfo=datetime.timezone.utc)
    local = at.astimezone(ZoneInfo(zone))
    return f"{local.strftime('%A')} {local.strftime('%I:%M %p').lstrip('0')}"


def _minutes(seconds: Optional[int]) -> str:
    """'12 minutes' or '3 hours' for an age in seconds."""
    mins = max(0, int(seconds or 0)) // 60
    return f"{mins} minutes" if mins < 120 else f"{mins // 60} hours"


def answer(reading: dict, zone: Optional[str] = None) -> dict:
    """What ``claude_limits`` returns: {text, state, weekly_percent,
    weekly_reset, five_hour_percent, five_hour_reset, extra_usage,
    extra_usage_percent, extra_usage_in_use, last_reading_age, zone}.

    ``reading`` is ``current_reading``'s dict. ``text`` is the sentence
    the Overseer can say; it says when the reading is stale or there is
    none, and never invents a figure.
    """
    zone = voice_now.zone_for(zone)
    state = reading.get("state") or "none"
    if state == "none":
        return {"state": "none", "zone": zone,
                "text": "There is no limit reading yet: the proxy has not "
                        "seen a Claude response, so the weekly figure is unknown."}
    weekly = _percent(reading.get("weekly_utilization"))
    five = _percent(reading.get("five_hour_utilization"))
    extra = _percent(reading.get("overage_utilization"))
    weekly_reset = _local(reading.get("weekly_reset_at"), zone)
    five_reset = _local(reading.get("five_hour_reset_at"), zone)
    age = reading.get("age_seconds")
    parts = []
    if weekly is not None:
        reset = f", resetting {weekly_reset}" if weekly_reset else ""
        parts.append(f"The weekly limit is {weekly} percent used{reset}.")
    else:
        parts.append("The reading has no weekly figure.")
    if five is not None:
        reset = f", resetting {five_reset}" if five_reset else ""
        parts.append(f"The five-hour window is {five} percent used{reset}.")
    in_use = reading.get("overage_in_use")
    if reading.get("overage_status") is not None or extra is not None:
        if in_use:
            tail = f" ({extra} percent used)" if extra is not None else ""
            parts.append(f"Extra usage is being charged{tail}.")
        else:
            parts.append(f"Extra usage is {reading.get('overage_status') or 'off'} "
                         "and not in use.")
    when = f"{_minutes(age)} ago" if age is not None else "at an unknown time"
    parts.append(f"Last reading {when}"
                 + (" and it is stale, so the figures may have moved." if state == "stale"
                    else "."))
    return {
        "text": " ".join(parts), "state": state,
        "weekly_percent": weekly, "weekly_reset": weekly_reset,
        "five_hour_percent": five, "five_hour_reset": five_reset,
        "extra_usage": reading.get("overage_status"),
        "extra_usage_percent": extra, "extra_usage_in_use": in_use,
        "last_reading_age": age, "zone": zone,
    }


def for_user(root: Path, user: str, cookie: Optional[str] = None,
             reading: Optional[dict] = None) -> dict:
    """``answer`` for the live reading, in the user's zone (the rtz
    ``cookie`` zone when there is one, else the saved zone, else
    America/Phoenix). ``reading`` is for tests."""
    path = user_zone.state_path(root)
    zone, source = (user_zone.resolve(cookie, path, user) if cookie
                    else user_zone.zone_for_user(path, user))
    data = reading if reading is not None else sc.current_reading(root)
    return answer(data, None if source == "utc" else zone)
