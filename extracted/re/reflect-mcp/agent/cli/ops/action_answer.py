# @scry.entry
# id: code.action-item-answer~13914146
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:cli", "cli", "topic:action-items", "action-items",
#        "topic:dashboard", "dashboard", "defer", "item-n"]
# summary: >
#   What each button of the dashboard's action item card does: an option,
#   free text, Verified (closes a test item's commitment when nothing else
#   is unticked), Didn't work (box marked and left unticked, the followup
#   released or a new one written), Done, Drop, Defer until a time and
#   Bring back. Also: answer_item, defer_item, deferred_until,
#   is_deferred, set_work, action item widget, question 951.
# rationale: >
#   The originator closes action items from the thread page and the Action
#   Items page (directives e73b46b8 and 9a625e4d); the item records stay
#   written by the item code, never by hand.
# applies: >
#   changing what an action item button does, changing how a deferred item
#   is hidden, filing the work field on an old item
# seeded_questions:
#   - "What does Verified on an action item do?"
#   - "How is an action item deferred?"
#   - "What happens on Didn't work?"
# @scry.entry.end
"""What the dashboard's action item buttons do (directives e73b46b8 and
9a625e4d): an option, free text, Verified, Didn't work, Done, Drop, Defer
and Bring back. Each writes to a request in the question registry; an
item file closed before the move takes no button.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Optional

from agent.cli.ops import action_item as ai
from agent.cli.ops import action_request_close
from agent.cli.ops import followup as fu
from agent.lib import question_requests as REQ

ACTIONS = ("option", "text", "verified", "failed", "done", "drop", "defer", "undefer")
# A Verified closes the commitment only for this need type. After a
# go-ahead, a key or a fact the track still has something to do with it.
CLOSES_ON_VERIFIED = ("test",)
MAX_DEFER = dt.timedelta(days=366)
_STAMP = "%Y-%m-%dT%H:%M:%SZ"


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def parse_stamp(value) -> Optional[dt.datetime]:
    text = ai._utc_text(value)
    try:
        return dt.datetime.strptime(text.split(".")[0].rstrip("Z") + "Z", _STAMP).replace(
            tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def is_deferred(deferred_until, now: Optional[dt.datetime] = None) -> bool:
    """Whether an item with this ``deferred_until`` is hidden now."""
    until = parse_stamp(deferred_until) if deferred_until else None
    return until is not None and until > (now or _now())


def _open_request(ref, tracks_dir) -> tuple[Path, dict, bool, dict]:
    """(tracks dir, header, closed, registry record) of what a button acts on."""
    td = ai._tracks(tracks_dir)
    hdr, done, doc = ai.item_view(ref, tracks_dir=tracks_dir)
    if doc is None:
        raise ai.ItemError("already_completed", f"item:{hdr.get('item')} is already closed")
    return td, hdr, done, doc


def defer_item(ref, until: str, *, tracks_dir: Optional[Path] = None) -> dict:
    """Hide an open request until ``until`` (UTC, or with an offset)."""
    td, hdr, done, doc = _open_request(ref, tracks_dir)
    if done:
        raise ai.ItemError("already_completed", f"item:{hdr.get('item')} is already closed")
    try:
        when = dt.datetime.fromisoformat(str(until).replace("Z", "+00:00"))
    except ValueError:
        raise ai.ItemError("argument", f"defer needs a date and time, got {until!r}")
    if when.tzinfo is None:
        raise ai.ItemError("argument", f"defer time needs a timezone, got {until!r}")
    when = when.astimezone(dt.timezone.utc)
    if not _now() < when <= _now() + MAX_DEFER:
        raise ai.ItemError("argument", "defer to a time in the next year, not the past")
    return action_request_close.defer(td, doc, when.strftime(_STAMP))


def undefer_item(ref, *, tracks_dir: Optional[Path] = None) -> dict:
    td, _hdr, _done, doc = _open_request(ref, tracks_dir)
    return action_request_close.undefer(td, doc)


def set_work(ref, work: str, *, tracks_dir: Optional[Path] = None) -> dict:
    """Set ``work`` on an open request filed before the field existed."""
    if work not in ai.WORK_VALUES:
        raise ai.ItemError("argument", f"work must be finished or stopped. {ai.WORK_HELP}")
    td, hdr, done, doc = _open_request(ref, tracks_dir)
    if done or not hdr.get("followup"):
        raise ai.ItemError("argument", f"item:{hdr.get('item')} is closed or blocks no followup")
    return action_request_close.set_work(td, doc, work)


def _reopen(td: Path, hdr: dict, words: str) -> Optional[str]:
    """A new followup on the owning track, for a "Didn't work" whose own
    followup was not released by it (gone, closed, or other items open)."""
    track, name = ai._parse_fu_ref(hdr["followup"])
    folder = fu._track_dir(track, td) / "followup"
    if not folder.parent.is_dir():
        return None
    folder.mkdir(parents=True, exist_ok=True)
    n = hdr.get("item")
    path = folder / f"{ai._utc_file_stamp()}-did-not-work-item-{n}.md"
    path.write_text(
        f"---\nfrom: originator\nstatus: open\n---\n\n# item:{n} did not work\n\n"
        f"The originator answered \"Didn't work\" to: {hdr.get('need')}\n\n"
        f"Their note: {words or '(none)'}\n\nThe followup it was filed on: {track}/{name}\n",
        encoding="utf-8")
    return str(path)


def _close_after_verified(td: Path, hdr: dict, result: dict) -> Optional[dict]:
    """Close the commitment the normal way, when the verified test was the
    last thing on it. The close gate refuses while any box is unticked."""
    if hdr.get(ai.NEED_TYPE_KEY) not in CLOSES_ON_VERIFIED or hdr.get(ai.WORK_KEY) == "stopped":
        return None
    if not result.get("released"):
        return None
    found = ai._find_followup_file(td, hdr["followup"])
    if not found or found[1] != "open":
        return None
    path, _state, instance, track = found
    closed = fu.close_followup(path.name, track=track, instance=instance or 0, tracks_dir=td)
    return closed if closed.get("ok") else None


def answer_item(ref, action: str, *, key: str = "", text: str = "", until: str = "",
                via: str = "dash", tracks_dir: Optional[Path] = None, questions_root=None) -> dict:
    """One button of an action item card. {ok, item, ...} or {ok: False,
    error, message}."""
    try:
        return _answer(ref, action, key, text, until, via, tracks_dir, questions_root)
    except ai.ItemError as exc:
        return exc.result()


def _answer(ref, action, key, text, until, via, tracks_dir, questions_root) -> dict:
    if action not in ACTIONS:
        raise ai.ItemError("argument", f"unknown action {action!r}")
    if action == "defer":
        return defer_item(ref, until, tracks_dir=tracks_dir)
    if action == "undefer":
        return undefer_item(ref, tracks_dir=tracks_dir)
    td = ai._tracks(tracks_dir)
    hdr, done, doc = ai.item_view(ref, tracks_dir=tracks_dir)
    words = " ".join(str(text or "").split())
    reminder = hdr.get(ai.NEED_TYPE_KEY) == "reminder"
    # A request to do something that is not a test is closed by Done.
    act = doc is not None and REQ.kind_of(doc) == "do" and doc.get("need_type") != "test"
    options = [o["key"] for o in hdr.get("options") or [] if isinstance(o, dict)]
    args: dict = {"outcome": None, "text": None, "forced": None, "note": words}
    if action == "option":
        if key not in options:
            raise ai.ItemError("unknown_option", f"{key!r} is not an option of this item")
        args["outcome"] = key
    elif action == "text":
        if not words:
            raise ai.ItemError("argument", "type an answer first")
        args.update(text=words, note="")
    elif action == "done":
        if not (reminder or act):
            raise ai.ItemError("argument", "Done is for something you do, not a question")
        args["outcome"] = "done"
    elif action in ("verified", "failed"):
        if reminder or options or (doc is not None and not doc.get("need_type")):
            raise ai.ItemError("argument", "this item has no Verified or Didn't work")
        args["forced"] = action
    else:
        args["forced"] = "dropped"
    if doc is None:
        raise ai.ItemError("already_completed", f"item:{hdr.get('item')} is already closed")
    result = action_request_close.complete(
        td, doc, outcome=args["outcome"], text=args["text"], via=via,
        forced=args["forced"], note=args["note"], tracks_dir=tracks_dir,
        questions_root=questions_root)
    if done or not hdr.get("followup"):
        return result
    if action == "verified":
        closed = _close_after_verified(td, hdr, result)
        result["closed"] = bool(closed)
    if action == "failed" and not result.get("released"):
        result["reopened"] = _reopen(td, hdr, words)
    return result
