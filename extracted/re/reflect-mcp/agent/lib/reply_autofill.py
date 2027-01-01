# @scry.entry
# id: code.reply-autofill~cd5f3c3b
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:track-send", "track-send", "topic:in-reply-to", "in-reply-to",
#        "topic:addendum", "addendum", "scope:lib", "lib", "q973"]
# summary: >
#   The send-side reply mark (question 973, answer pk). find_reply_target
#   scans a send's subject and body for message ids (UUIDs) and answers
#   the one id that names a message earlier delivered to the same track
#   (agent/lib/message_index.find_in_track); zero or two or more resolved
#   ids answer None. addendum_without_reply is the violation that refuses
#   a subject starting with Addendum (any case) when no reply mark is
#   set, explicit or auto-filled. Called by send_to_track
#   (agent/cli/ops/track.py), so the CLI and the MCP tool both get it.
#   A plan unit's delivery (plan_dispatch.deliver_unit) turns the
#   auto-fill off with autofill_reply=False: it names its own replies,
#   and a retry's text names the failed message's id.
#   Also: reply auto-fill, in_reply_to autofill, unmarked addendum
#   refused, addendum_without_reply, named message id, reply mark.
# rationale: >
#   Without in_reply_to the dispatcher gives an addendum to any free
#   instance; senders forgot -r, so the send fills the mark itself and
#   refuses an Addendum that has none.
# applies: >
#   changing the reply auto-fill, changing what an unmarked Addendum
#   send refuses, debugging a send that gained or lost in_reply_to
# seeded_questions:
#   - "When does track send auto-fill in_reply_to?"
#   - "Why was my Addendum send refused?"
#   - "addendum_without_reply"
#   - "Why is a plan retry not marked as a reply?"
# @scry.entry.end
"""The reply mark a send fills in itself, and the unmarked-Addendum refusal."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from agent.lib import message_index

#: A message id in a body or subject is a UUID (the frontmatter ``id:``).
UUID_RE = re.compile(
    r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}"
    r"-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")

#: At most this many distinct ids are resolved for one send.
MAX_IDS = 20


def named_message_ids(text: str) -> list[str]:
    """The distinct UUID-shaped ids in ``text``, in order of appearance."""
    return list(dict.fromkeys(UUID_RE.findall(text or "")))[:MAX_IDS]


def find_reply_target(tracks_dir: Path, track: str,
                      subject: str, body: str) -> Optional[str]:
    """The one earlier message this send names, or None.

    An id counts when it names a message delivered to ``track`` (its own
    inbox folders, consumed included). Exactly one such id answers it;
    zero or several answer None, leaving the mark to the sender.
    """
    found: list[str] = []
    for mid in named_message_ids(f"{subject}\n{body}"):
        try:
            if message_index.find_in_track(tracks_dir, track, mid) is not None:
                found.append(mid)
        except Exception:  # noqa: BLE001 - a broken index must not block a send
            return None
        if len(found) > 1:
            return None
    return found[0] if len(found) == 1 else None


def addendum_without_reply(subject: str,
                           in_reply_to: Optional[str]) -> Optional[dict]:
    """The violation for an Addendum subject with no reply mark, or None."""
    if (subject or "").strip().lower().startswith("addendum") and not in_reply_to:
        return {
            "code": "addendum_without_reply",
            "field": "in_reply_to",
            "message": (
                "The subject starts with 'Addendum' but the message has no "
                "reply mark. Use -r <id> (or --addendum <id>) with the id: "
                "of the original message, or name that id in the body so "
                "the send can fill the mark itself."),
        }
    return None
