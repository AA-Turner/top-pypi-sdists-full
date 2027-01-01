# @scry.entry
# id: code.voice-closed-questions~1731c5e5
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:overseer", "overseer",
#        "topic:question-registry", "question-registry",
#        "scope:dashboard", "dashboard"]
# summary: >
#   Before text reaches the /voice Overseer, each question block in it
#   whose question is no longer open in the registry is replaced by one
#   bracketed line that says it is answered or closed. Used on the turn
#   queue's release (POST /voice/questions/current), the ask ledger
#   (list_reflect_asks), the reconnect note, and the read tool. The same pass
#   notes each directive draft the text names that was since sent. Also:
#   answered question read out again, stale question, question 1042,
#   already answered, closed question, superseded question on a call.
# rationale: >
#   An ask's result holds the question block as it was when written; an
#   answer given by another path was not checked before the Overseer read
#   it out (originator bug, 2026-12-26).
# applies: >
#   adding a path that hands the Overseer text holding questions,
#   changing how a question block is recognised
# seeded_questions:
#   - "Why did the Overseer read out an answered question?"
#   - "closed question block replaced before relay"
# @scry.entry.end
"""Take answered and withdrawn questions out of text for the Overseer."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from agent.dashboard import voice_asks_reposed as reposed
from agent.dashboard import voice_nato
from agent.dashboard import voice_sent_drafts
from agent.lib import questions as Q

_log = logging.getLogger(__name__)

_ANSWER_CHARS = 200


def note(view: dict) -> str:
    """The one line that stands in place of a closed question's block."""
    n = view["n"]
    if view.get("state") == "answered" and view.get("answers"):
        last = view["answers"][-1]
        keys = last.get("keys") or []
        said = " and ".join(voice_nato.spell(k) for k in keys)
        if not said:
            said = " ".join(str(last.get("text") or "").split())[:_ANSWER_CHARS]
        as_what = f" as {said}" if said else ""
        return (f"[Question {n} is already answered{as_what}. It is not "
                "open: do not read it out or ask it. At most say one short "
                f"line, such as \"you already answered {n}{as_what}\".]")
    new = (view.get("closed") or {}).get("superseded_by")
    how = f"replaced by question {new}" if new else "withdrawn"
    return (f"[Question {n} was {how}. It is not open: do not read it out "
            "or ask it.]")


def mark(text, root: Optional[Path] = None):
    """``text`` as the Overseer may be given it now: closed questions marked
    (_mark_questions), and each draft it names that has since been sent or
    dropped noted (voice_sent_drafts.annotate)."""
    return voice_sent_drafts.annotate(_mark_questions(text, root), root=root)


def _mark_questions(text, root: Optional[Path] = None):
    """``text`` with every closed question's block replaced by note().
    Anything that is not a string holding a bold numbered question comes
    back as it is, and so does the text when the registry cannot be
    read."""
    if not isinstance(text, str) or not reposed.has_header(text):
        return text
    try:
        numbers = {n for _i, _j, n, _w in reposed._headers(text.split("\n"))}
        closed = {}
        for n in numbers:
            out = Q.show(n=n, root=root)
            view = out.get("question") if out.get("found") else None
            if view and view.get("state") != "open":
                closed[n] = view
        parts = reposed.split(text, closed, set()) if closed else None
    except Exception:  # noqa: BLE001 - a stale block beats a lost result
        _log.warning("voice_closed_questions: registry not read", exc_info=True)
        return text
    if parts is None:
        return text
    return "\n\n".join(note(closed[p["n"]]) if "n" in p else p["text"]
                       for p in parts)


def mark_rows(rows: list[dict], root: Optional[Path] = None) -> list[dict]:
    """Rows of the reconnect window with their "text" marked."""
    return [{**r, "text": mark(r.get("text"), root)} for r in rows]


def mark_files(body: dict, root: Optional[Path] = None) -> dict:
    """The answer of the read tool with each file's text marked."""
    for row in body.get("files") or []:
        for field in ("text", "content"):
            if field in row:
                row[field] = mark(row[field], root)
    return body
