# @scry.entry
# id: code.voice-ask-subject~091c2e64
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:voice", "voice", "scope:dashboard", "dashboard", "voice-ask-router", "ask_reflect", "topic:routing", "routing"]
# summary: >
#   What a voice ask is about, read by code and not by a model. Used by
#   the ask router and the ask titler. checked_subject() cuts an
#   already-answered check ask down to its question block and claim,
#   dropping the fixed instruction and the call's spoken lines.
#   subject_mismatch() says that a reply names an item, question, unit
#   code or design that the earlier ask never mentions, so it cannot be
#   folded into it. says_new_ask() spots the originator or the Overseer
#   saying it is a new ask. last_said() picks the line the Overseer
#   last read out. Also: forced new ask, new_ask, not an addendum, wrong
#   merge, wrong coupling, subject guard, action item number, go-ahead,
#   check_already_answered title.
# rationale: >
#   On 2026-12-29 the Haiku router filed two go-aheads under unrelated
#   asks and returned "same" on every retry, though both texts named
#   their subject (item 243, T2). A model prompt alone cannot be relied
#   on for that, and a test cannot pin it.
# applies: >
#   changing when a voice ask is folded into an earlier one, adding a
#   way to force a new ask, changing what the ask titler reads, changing
#   the already-answered check's ask text
# seeded_questions:
#   - "Why did a go-ahead start a new ask instead of an addendum?"
#   - "How does the originator force a new ask?"
#   - "What subject does an already-answered check ask have?"
#   - "subject_mismatch says_new_ask"
# @scry.entry.end
"""What a voice ask is about, and whether a new request matches it."""
from __future__ import annotations

import re
from typing import Iterable

from agent.lib.go_ahead import originator_words

# The text of a check_already_answered ask (voice_answer_check._check).
CHECK_LEAD = "The originator believes this was already answered or decided."
_SPOKEN = "Spoken lines ("
_CLAIM = re.compile(
    r"\n\nThe originator's claim, word for word: \"(.*)\"\s*$", re.DOTALL)

# Items and questions share one numbering (the question registry).
_NUMBERED = re.compile(
    r"\b(?:items?|questions?)\s+(?:number\s+)?#?(\d{1,5})\b|\bq(\d{2,5})\b",
    re.IGNORECASE)
_CODE = re.compile(r"\b[A-Z]{1,2}\d{1,2}\b")
_DOC = re.compile(r"\b(?:design|spec)\.[a-z0-9]+(?:-[a-z0-9]+)*")

# "a new ask", "a separate ask", "its own ask", "not an addendum".
# A "new ask button" is a thing to build, not an order.
_NEW_ASK = re.compile(
    r"(?<!\bnot )\ban?\s+(?:brand[- ]new|new|separate)(?:,? separate)?\s+ask\b"
    r"(?!\s+(?:button|field|form|page|box|row|card|flag|parameter|tool)\b)"
    r"|\bnot an addendum\b|\b(?:its|it's)\s+own\s+ask\b"
    r"|^(?:new|separate) ask\b", re.IGNORECASE)

SHORT_REPLY_WORDS = 8
SAID_WORDS = 8      # a shorter Overseer line reads nothing out ("Go ahead.")


def checked_subject(text) -> str:
    """For an already-answered check ask, the question block and the
    originator's claim; any other text as it is. The instruction and the
    call's spoken lines are not what the ask is about."""
    text = str(text or "")
    if not text.startswith(CHECK_LEAD):
        return text
    claim = _CLAIM.search(text)
    _lead, _, rest = text.partition("\n\n")
    block = rest.split(_SPOKEN, 1)[0].strip() if _SPOKEN in rest else ""
    parts = [block, claim.group(1).strip() if claim else ""]
    return "\n\n".join(p for p in parts if p) or text


def says_new_ask(text) -> bool:
    """Whether the request says it is a new ask. What follows "Context:"
    is background the Overseer adds ("... instead of sending it as a new
    ask") and is not read."""
    head = " ".join(str(text or "").split()).split("Context:", 1)[0]
    return bool(_NEW_ASK.search(head)
                or _NEW_ASK.search(originator_words(head)[0]))


def short_reply(text) -> bool:
    """Whether the originator's own words are a short reply, which
    answers whatever was just read out."""
    words, _quoted = originator_words(text)
    words = words.split("Context:", 1)[0]
    return 0 < len(words.split()) <= SHORT_REPLY_WORDS


def last_said(lines: Iterable[dict], conv: str = "") -> str:
    """The Overseer's newest line that says something, among the call's
    spoken lines (call_summary.call_lines), or ""."""
    for row in reversed(list(lines)):
        if row.get("who") != "Overseer" or (conv and row.get("conv") != conv):
            continue
        text = str(row.get("text") or "")
        if len(text.split()) >= SAID_WORDS:
            return text
    return ""


def _numbers(text: str) -> set[str]:
    return {a or b for a, b in _NUMBERED.findall(text)}


def _names(text: str) -> set[str]:
    return set(_CODE.findall(text)) | set(_DOC.findall(text))


def subject_mismatch(text: str, subject: str, just_said: str = "") -> str:
    """What ``text`` names when ``subject`` (the earlier ask's words and
    result) mentions none of it, or "". A short reply that names nothing
    takes its names from ``just_said``. Numbers decide when there are
    any; else unit codes and design ids."""
    named = str(text or "")
    if not (_numbers(named) or _names(named)) and short_reply(named):
        named = str(just_said or "")
    numbers = _numbers(named)
    if numbers:
        for n in numbers:
            if re.search(rf"(?:(?<![\w.])|(?<=\bq)){n}(?!\w)", subject):
                return ""
        return ", ".join(f"#{n}" for n in sorted(numbers, key=int))
    names = _names(named)
    for name in names:
        if re.search(rf"(?<![A-Za-z0-9]){re.escape(name)}(?![A-Za-z0-9])",
                     subject, re.IGNORECASE):
            return ""
    return ", ".join(sorted(names))
