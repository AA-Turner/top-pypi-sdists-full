# @scry.entry
# id: code.message-links~249855c1
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:message-links", "message-links", "topic:inbox", "inbox",
#        "topic:track-send", "track-send", "scope:lib", "lib"]
# summary: >
#   The dashboard link to an inbox message that keeps working after
#   routing moves the file. message_path(to, name) is /t/<track>/cm/<file>
#   for a track's message and /m/<file> for one in the originator's
#   inbox; message_url adds the dashboard host the email links use.
#   inbox_file(path) reads a project path of the shape
#   agent/runtime/tracks/<track>/inbox/<file>.md (or the inbox of one of
#   the track's instances) and returns (track, file), which is how the
#   Files page knows a missing path was a message. Also: dashboard_link,
#   cm link, consumed message link, stable message link, dead inbox
#   link, /fs inbox path, routing-hold, message_url, message_path.
# rationale: >
#   A link to /fs/.../inbox/<file> died within seconds, because routing
#   moves the file to a hold, an instance's inbox or a consumed folder.
#   One rule for the link that does not die, shared by track send, the
#   wake page's Sent list and the Files page's redirect.
# applies: >
#   linking a sent message, printing a link from track send, redirecting
#   a missing inbox path, adding a place that links to a message
# seeded_questions:
#   - "What link do I give for a message I sent to a track?"
#   - "Why did my /fs inbox link stop working?"
#   - "stable link to an inbox message"
# @scry.entry.end
"""Links to inbox messages that survive routing (originator bug 1cb5f1f8)."""
from __future__ import annotations

import re

from agent.lib.dashboard_url import dashboard_url

# agent/runtime/tracks/<track>/inbox/<file>.md, or the same under
# .instances/<n>/. A file in a routing or consumed subfolder is not this
# shape: nobody is handed a link to one.
_INBOX_FILE_RE = re.compile(
    r"^agent/runtime/tracks/(?P<track>[A-Za-z0-9][A-Za-z0-9._-]*)/"
    r"(?:\.instances/\d+/)?inbox/(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*\.md)$")


def message_path(to: str, name: str) -> str:
    """The dashboard page of message file ``name`` sent to ``to``.

    The page looks in every folder the message can be in (waiting,
    held, an instance's inbox, consumed), so the link holds while the
    file moves. The originator's inbox has its own page.
    """
    return f"/m/{name}" if to == "originator" else f"/t/{to}/cm/{name}"


def message_url(to: str, name: str) -> str:
    """``message_path`` as a full link on the dashboard."""
    return dashboard_url() + message_path(to, name)


def id_url(msg_id: str) -> str:
    """The link to a message by the id in its header, as a full link.

    ``/msg/<id>`` redirects to the message's page wherever routing has
    moved it (agent/lib/message_index.py).
    """
    return f"{dashboard_url()}/msg/{msg_id}"


def inbox_file(path: str) -> tuple[str, str] | None:
    """(track, file name) when ``path`` is an inbox message file's project path, else None."""
    m = _INBOX_FILE_RE.match(path.strip("/"))
    if not m or m["track"] == "originator":
        return None
    return m["track"], m["name"]
