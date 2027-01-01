# @scry.entry
# id: code.voice-item-ref~12f2cd71
# kind: code
# status: active
# weight: 0.6
# tags: ["scope:dashboard", "dashboard", "topic:action-items",
#        "action-items", "topic:voice", "voice", "overseer"]
# summary: >
#   What the /voice Overseer's tools need to know about an action item:
#   the question that backs it, whether it is completed and with what
#   answer, the item a question backs, and whether every item a message
#   in the originator's inbox asks about is completed. Read only. Also:
#   answered item read out as still waiting, item 250, question 1261,
#   list_activity, QUESTION SETTLED, check_already_answered.
# rationale: >
#   On 2026-12-29 the Overseer read out an answered action item as still
#   waiting: the request message stayed unread and nothing tied item 250
#   to question 1261.
# applies: >
#   changing what the Overseer is told about action items, matching a
#   spoken item number to its question
# seeded_questions:
#   - "Why did the Overseer read an answered action item as still open?"
#   - "Which question backs an action item?"
# @scry.entry.end
"""Action items as the /voice tools see them."""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Optional

_log = logging.getLogger(__name__)

_ITEM_REF = re.compile(r"item\s*[:#]?\s*(\d+)", re.I)


def _tracks_dir(root: Optional[Path]) -> Optional[Path]:
    return Path(root) / "agent/runtime/tracks" if root else None


def item_info(root: Optional[Path], n: int) -> Optional[dict]:
    """{item, question, closed, outcome, need} of action item ``n``, None
    when there is no such item or it cannot be read."""
    from agent.cli.ops import action_item as ai  # noqa: PLC0415
    try:
        hdr, closed, doc = ai.item_view(f"item:{int(n)}",
                                        tracks_dir=_tracks_dir(root))
        outcome = ""
        if closed:
            if doc is not None:
                from agent.cli.ops import action_requests  # noqa: PLC0415
                kind, words, _ = action_requests.outcome_of(doc)
            else:
                kind = str(hdr.get("outcome_kind") or "")
                words = str(hdr.get("outcome") or "")
            outcome = words or kind
        qn = doc["n"] if doc is not None else hdr.get("question")
        qn = int(qn) if str(qn or "").isdigit() else None
        return {"item": int(n), "question": qn, "closed": bool(closed),
                "outcome": outcome, "need": str(hdr.get("need") or "")}
    except ai.ItemError:
        return None
    except Exception:  # noqa: BLE001 - an unread item is not a closed one
        _log.warning("voice_item_ref: item %s not read", n, exc_info=True)
        return None


def item_for_question(root: Optional[Path], qn: int) -> Optional[int]:
    """The action item question ``qn`` backs, if it backs one."""
    from agent.cli.ops import action_requests  # noqa: PLC0415
    from agent.lib import question_requests as REQ  # noqa: PLC0415
    try:
        doc = action_requests.doc_of(root, qn)
        if not doc:
            return None
        if action_requests.is_request(doc):
            td = _tracks_dir(root)
            if td is None:
                return REQ.item_of(doc) or int(qn)
            moved = action_requests.moved_files(td).get(int(qn))
            return action_requests.number_of(doc, moved[1] if moved else None)
        return REQ.item_of(doc)
    except Exception:  # noqa: BLE001 - the note goes without the item
        _log.warning("voice_item_ref: question %s not read", qn, exc_info=True)
        return None


def all_items_closed(root: Path, listed) -> bool:
    """True when a message's ``action_items:`` value names at least one
    item and every one it names is completed."""
    numbers = {int(n) for n in _ITEM_REF.findall(str(listed or ""))}
    if not numbers:
        return False
    for n in numbers:
        info = item_info(root, n)
        if info is None or not info["closed"]:
            return False
    return True
