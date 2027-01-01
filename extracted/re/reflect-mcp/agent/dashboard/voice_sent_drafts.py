# @scry.entry
# id: code.voice-sent-drafts~72732e83
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:voice", "voice", "topic:directive-draft", "directive-draft",
#        "topic:pinned", "pinned", "scope:dashboard", "dashboard"]
# summary: >
#   What the draft registry says about a draft an ask wrote about: sent, dropped or
#   still waiting. Pinned, the reconnect note, the ask page's results, the ask ledger
#   and the read tool ask here, so a draft sent from another session (reflect chat)
#   is not listed or described as unsent. Also: sent directive called a draft,
#   not recorded as sent, stale draft in Pinned, annotate, block_closed.
# rationale: >
#   Pinned took "sent" only from the ask's own later ledger lines, so a draft sent
#   from reflect chat stayed listed as unsent and the Overseer told the originator
#   a shipped build was never sent (originator bug, 2026-12-28).
# applies: >
#   changing how Pinned decides a draft is unsent, adding a path that hands a fork or
#   the Overseer text that says whether a directive was sent
# seeded_questions:
#   - "Why did the Overseer call a sent directive an unsent draft?"
#   - "How does Pinned know a draft was sent from another session?"
# @scry.entry.end
"""Whether a draft an ask described has since been sent or dropped."""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Optional

_log = logging.getLogger(__name__)

DRAFT_ID = re.compile(r"internal\.directive-draft-[A-Za-z0-9_.-]+?~[0-9a-f]{8}")
_DRAFT_LINE = re.compile(r"^\s*(?:[-*]\s*)?draft:\s*\S*?(" + DRAFT_ID.pattern + ")",
                         re.MULTILINE | re.IGNORECASE)
_HEAD = re.compile(r"^directive to\s+`?([A-Za-z0-9_-]+)`?\s*:\s*(.+)$", re.IGNORECASE)


def closed_drafts(root: Optional[Path] = None) -> dict[str, dict]:
    """The drafts that are no longer waiting to be sent, by id: the sent and
    the dropped ones. Empty when the drafts cannot be read."""
    try:
        from agent.lib import drafts  # noqa: PLC0415
        rows = drafts.list_drafts(include_closed=True, root=root)
    except Exception:  # noqa: BLE001 - a draft fault never blocks a page
        _log.warning("voice_sent_drafts: drafts not read", exc_info=True)
        return {}
    return {r["id"]: r for r in rows if r["state"] != "draft"}


def block_draft_id(block: dict) -> Optional[str]:
    """The draft a PENDING block's ``draft:`` line names."""
    m = _DRAFT_LINE.search(block.get("body") or "")
    return m.group(1) if m else None


def _norm(subject: str) -> str:
    return " ".join(subject.lower().split()).strip("`").rstrip(".")


def block_closed(block: dict, closed: dict[str, dict]) -> bool:
    """True when the draft this PENDING block describes was sent or dropped.
    The block's ``draft:`` line names it. A block with no such line matches a
    closed draft of the same track and subject, closed after the block was
    written."""
    draft_id = block_draft_id(block)
    if draft_id:
        return draft_id in closed
    m = _HEAD.match(block.get("head") or "")
    if not m:
        return False
    track, subject = m.group(1).lower(), _norm(m.group(2))
    at = block.get("at") or ""
    return any(d["to"].lower() == track and _norm(d["subject"]) == subject
               and (d.get("closed_at") or "") >= at
               for d in closed.values())


def _note(d: dict) -> str:
    what = f'the draft directive to {d["to"]}, "{d["subject"]}" ({d["id"]}),'
    if d["state"] == "sent":
        link = f" ({d['sent_link']})" if d.get("sent_link") else ""
        return (f"[Draft registry: {what} was sent at {d.get('closed_at')}"
                f"{link}. It is not an unsent draft: do not call it one or offer "
                "to send it.]")
    return (f"[Draft registry: {what} was dropped at {d.get('closed_at')}. "
            "It is not waiting to be sent.]")


def annotate(text, closed: Optional[dict[str, dict]] = None,
             root: Optional[Path] = None):
    """``text`` led by one line for each draft it names that has been sent or
    dropped, so a later cut of the text does not lose it. Anything that is not
    a string naming such a draft comes back as it is."""
    if not isinstance(text, str) or "internal.directive-draft-" not in text:
        return text
    if closed is None:
        closed = closed_drafts(root)
    named = dict.fromkeys(DRAFT_ID.findall(text))
    notes = [_note(closed[i]) for i in named if i in closed]
    return "\n\n".join([*notes, text]) if notes else text
