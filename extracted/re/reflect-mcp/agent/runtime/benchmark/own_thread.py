# <!-- @scry.entry
# id: code.planner-own-thread-rule~c0a4a12b
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:planning-pass", "planning-pass", "topic:threads", "threads", "scope:reflect-worker"]
# summary: >
#   Rule L30 (question 1036, answer vk): a request with no reply mark
#   (in_reply_to) that does not call itself an addendum, amendment or
#   correction always opens its own thread. The planning pass shows its
#   model no attach candidates for such a message. Decisions, reports and
#   other kinds are not covered. Also: opens_own_thread, calls_itself,
#   request joined to an older thread, attach candidates, new deliverable.
# rationale: >
#   The planner model joined separate requests to older threads, and that
#   work then had no thread or title of its own.
# applies: >
#   changing when a message joins an older thread, changing the wording
#   that counts as an addendum, debugging a request that opened its own
#   thread
# seeded_questions:
#   - "Why did my request open a new thread instead of joining one?"
#   - "What makes a message count as an addendum or correction?"
#   - "L30 opens_own_thread"
# @scry.entry.end -->
"""L30: which messages always open their own thread."""
from __future__ import annotations

import re

from agent.runtime.holders import first_frontmatter

# A directive: work somebody asks for. A decision (mostly a question's
# answer) and a report stay with the model.
_REQUEST_KINDS = frozenset({"request", "deploy-request", "directive"})

_WORD = r"(?:addendum|amendment|correction)"
_ORDINAL = r"(?:(?:second|third|fourth|another|2nd|3rd|4th)\s+)?"

# The subject starts with the word ("Addendum: ...", "Amend the mocks").
_SUBJECT_START = re.compile(
    rf"^\W*{_ORDINAL}(?:{_WORD}|amend(?:s|ing)?)\b", re.IGNORECASE)
# Or labels itself inside: "P11: addendum, ...", "... (addendum)",
# "U767-D addendum: ...". A quoted word ('addendum, new ask') is not one.
_SUBJECT_LABEL = re.compile(
    rf"(?<![\w'\"‘“`])(?:\({_WORD}\b|{_WORD}(?:\s+\d+)?\s*(?:[:,)]|$))",
    re.IGNORECASE)
# The body's first line of text says so ("**Correction: ...").
_BODY_START = re.compile(
    rf"^[\s>*_`-]*(?:this\s+is\s+an?\s+)?{_ORDINAL}{_WORD}\b", re.IGNORECASE)

_ABSENT = frozenset({"", "null", "none", "~", "false"})


def _value(fm: dict[str, str], key: str) -> str:
    return fm.get(key, "").strip().strip("'\"").strip()


def _first_body_line(text: str) -> str:
    """The first line under the frontmatter that is not a heading."""
    parts = text.split("\n---", 1) if text.startswith("---") else ["", text]
    body = parts[1] if len(parts) == 2 else ""
    for line in body.splitlines()[1 if text.startswith("---") else 0:]:
        if line.strip() and not line.lstrip().startswith("#"):
            return line
    return ""


def calls_itself_a_change(text: str) -> bool:
    """Whether a message calls itself an addendum, amendment or correction:
    in its frontmatter (``addendum: true``), subject or first line."""
    fm = first_frontmatter(text)
    subject = _value(fm, "subject")
    return (
        _value(fm, "addendum").lower() not in _ABSENT
        or bool(_SUBJECT_START.search(subject))
        or bool(_SUBJECT_LABEL.search(subject))
        or bool(_BODY_START.search(_first_body_line(text)))
    )


def opens_own_thread(text: str) -> bool:
    """L30: a request with no reply mark that does not call itself an
    addendum, amendment or correction."""
    fm = first_frontmatter(text)
    return (
        _value(fm, "kind").lower() in _REQUEST_KINDS
        and _value(fm, "in_reply_to").lower() in _ABSENT
        and not calls_itself_a_change(text)
    )
