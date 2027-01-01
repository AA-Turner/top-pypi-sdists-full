# @scry.entry
# id: code.voice-channel-info-tool~ee2a533a
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:voice-tools"
#   - "voice-tools"
#   - "topic:channels"
#   - "channels"
#   - "channel-info"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   The Overseer's channel_info tool (U16 of the page action language
#   build): read only. Given a channel's name or id it returns the
#   channel's description (a topic's purpose, a live board's track
#   summary), its kind, whether it is open, its post count, when it last
#   had a post, and who is on it: the member tracks of a topic, or the
#   instances that have posted on a live board, busiest first. It reads
#   the same records as the Channel info and Members tabs of the channel
#   sheet (agent/dashboard/core/channels.py), so voice and the page agree.
#   The page has no voice route to open that sheet, so a spoken "who is
#   in this channel" is answered by this tool. Also: channel_info,
#   who is in this channel, show members, channel description, channel
#   purpose, topic channel members, live board instances, voice read
#   tool, audit F6.5, U16.
# rationale: >
#   The channel list already holds the description and member names, but
#   voice could only see them by opening the sheet on screen. A read tool
#   gives the Overseer the facts without a page, on every page and in a
#   text-only chat.
# applies: >
#   adding a field to the channel_info answer, changing how a channel is
#   matched by name, answering a spoken question about a channel's
#   members or purpose, debugging channel_info
# seeded_questions:
#   - "How does the Overseer say who is in a channel?"
#   - "What does the channel_info tool return?"
#   - "channel_info voice tool members description"
#   - "Which channel does channel_info pick for a name?"
# @scry.entry.end
"""The Overseer's ``channel_info`` tool: a channel's facts and members.

One function, ``for_user``, used by every path that runs the tool: the
webhook route a voice provider calls, the page route a call without
server tools uses (Gemini Live), and the typed-chat path. It reads the
channel records the dashboard's own channel list reads
(``agent.dashboard.core.channels``) and changes nothing.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Optional

from agent.dashboard.core import channels as core

MEMBERS_KEPT = 30     # member names put in the answer
CHOICES_KEPT = 40     # channel names listed when no name was given

TOOL: dict = {
    "name": "channel_info",
    "description": (
        "Returns what the Channels page shows in a channel's Channel "
        "info and Members tabs: its description, whether it is a live "
        "board (one per track) or a topic channel, whether it is "
        "open, its number of posts, when it last had a post, and who "
        "is on it. Call it BEFORE answering \"who is in this channel\", "
        "\"what is this channel for\", \"show channel info\" or "
        "\"show members\". Give the channel's name, for example "
        "\"queue-triage\" or \"architect\", with or without the "
        "number sign. Read only: it posts nothing. Say the facts from "
        "text in a sentence or two. Returns {text, id, name, type, "
        "closed, description, post_count, last_at, member_count, "
        "members, more_members}, or {error, channels} when the name "
        "matches no channel or more than one."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "channel": {
                "type": "string",
                "description": (
                    "The channel's name, such as \"queue-triage\", or "
                    "its id, such as \"topics/queue-triage\" or "
                    "\"live/architect\"."
                ),
            },
        },
        "required": ["channel"],
    },
    "runs_on": "server",
}


def _iso(ts: float) -> Optional[str]:
    if ts <= 0:
        return None
    return dt.datetime.fromtimestamp(
        ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _norm(text: str) -> str:
    return (text or "").strip().lstrip("#").strip().lower()


def match(channels: list[dict], wanted: str) -> tuple[list[dict], str]:
    """The channels ``wanted`` names, and how it matched.

    ``wanted`` is an id (``topics/x``), a name (``x``, with or without a
    number sign) or, failing both, a name that contains it. The first
    way that finds anything wins, so an exact name is never shadowed by a
    longer one that contains it.
    """
    w = _norm(wanted)
    if not w:
        return [], "none"
    by_id = [c for c in channels if c["id"].lower() == w]
    if by_id:
        return by_id, "id"
    exact = [c for c in channels if _norm(c["name"]) == w]
    if exact:
        return exact, "name"
    hyphen = w.replace(" ", "-")
    exact = [c for c in channels if _norm(c["name"]) == hyphen]
    if exact:
        return exact, "name"
    part = [c for c in channels if w in _norm(c["name"]) or hyphen in _norm(c["name"])]
    return part, "contains"


def _kind_phrase(ch: dict) -> str:
    return ("the live board of track " + ch["name"]
            if ch["type"] == "live" else "a topic channel")


def _text(ch: dict, desc: str, names: list[str], more: int) -> str:
    state = "closed" if ch["closed"] else "open"
    n = ch["post_count"]
    parts = [f"{ch['name']} is {_kind_phrase(ch)}, {state}, with "
             f"{n} post{'' if n == 1 else 's'}."]
    parts.append(f"What it is for: {desc}" if desc else
                 "It has no description.")
    if not names and not more:
        parts.append("No instance has posted here yet." if ch["type"] == "live"
                     else "It has no named members, so it is open to all tracks.")
    else:
        who = ("Instances that have posted, most posts first: "
               if ch["type"] == "live" else "Members: ")
        tail = f", and {more} more" if more else ""
        parts.append(who + ", ".join(names) + tail + ".")
    return " ".join(parts)


def answer(channels: list[dict], tracks_dir: Path, wanted: str) -> dict:
    """What ``channel_info`` returns for the channel named ``wanted``."""
    found, how = match(channels, wanted)
    if not _norm(wanted):
        shown = [c["id"] for c in channels[:CHOICES_KEPT]]
        return {"error": "Give the channel's name.", "channels": shown}
    if not found:
        shown = [c["id"] for c in channels[:CHOICES_KEPT]]
        return {"error": f"No channel matches {wanted!r}.", "channels": shown}
    if len(found) > 1:
        return {"error": f"{wanted!r} matches more than one channel: say "
                         "which, by id.", "channels": [c["id"] for c in found]}
    ch = found[0]
    desc = core.channel_desc(ch, tracks_dir) if (
        ch["post_count"] or ch["type"] == "topic") else ""
    names = core.member_names(ch)
    kept, more = names[:MEMBERS_KEPT], max(0, len(names) - MEMBERS_KEPT)
    return {
        "text": _text(ch, desc, kept, more),
        "id": ch["id"], "name": ch["name"], "type": ch["type"],
        "closed": ch["closed"], "description": desc,
        "post_count": ch["post_count"], "last_at": _iso(ch["last_at"]),
        "member_count": len(names), "members": kept, "more_members": more,
    }


def for_user(root: Path, user: str, wanted: str = "") -> dict:
    """``answer`` read from the project at ``root``. Never raises: a
    folder that cannot be read gives {error}. ``user`` is unused today
    (the channel list is not split by user) and kept so every
    voice tool takes the same first arguments."""
    channels_dir = Path(root) / "agent" / "channels"
    tracks_dir = Path(root) / "agent" / "runtime" / "tracks"
    try:
        channels = core.all_channels(channels_dir)
        return answer(channels, tracks_dir, str(wanted or ""))
    except OSError as exc:
        return {"error": f"The channels could not be read: {exc}"}
