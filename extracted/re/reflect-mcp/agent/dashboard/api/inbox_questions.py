# @scry.entry
# id: code.dashboard-api-inbox-questions~32a7c518
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:inbox", "inbox",
#        "topic:question-registry", "question-registry",
#        "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   The questions an inbox message poses or names, as cards for the
#   message view (originator request, ask d63b42b1, 2026-12-28).
#   message_questions(body, render_md) detects numbered question blocks
#   with question_lint.find_blocks (any registry state) and bare
#   "question N" / "questions N and M" references (open only), skips
#   fenced code, dedupes by number in body order, and returns at most
#   five QuestionBlockData cards plus the remaining numbers. A registry
#   read failure returns no cards, never an error: the message still
#   renders. registry_fingerprint() is the registry log's fingerprint
#   for the message's ETag, so an answer invalidates a held 304. Also:
#   inbox question detection, message question cards, bare question
#   reference, question overflow, more_questions, registry fingerprint.
# rationale: >
#   The originator answers a question from the message that poses it,
#   without leaving the inbox; detection reads the body because the
#   registry records no source-message id.
# applies: >
#   changing which questions an inbox message cards, changing the
#   Message API's questions fields, debugging a missing or extra card
# seeded_questions:
#   - "How does the inbox API detect questions in a message?"
#   - "Why does a bare reference to an answered question get no card?"
#   - "inbox message question detection"
# @scry.entry.end
"""Questions an inbox message poses or names, as the question card takes them."""
from __future__ import annotations

import re
from typing import Callable

from agent.dashboard.api import questions as qapi
from agent.dashboard.api.http import file_fingerprint
from agent.lib import question_lint
from agent.lib import questions as Q

#: "question 12", "questions 12 and 13", "question 12, 13 or 14".
_REF = re.compile(r"\bquestions?[ \t]+(\d{1,9}(?:[ \t]*(?:,|and|&|or)[ \t]*\d{1,9})*)",
                  re.IGNORECASE)
_NUM = re.compile(r"\d{1,9}")

#: At most this many cards; the rest are returned as numbers only.
CARD_LIMIT = 5


def _blank_fences(body: str) -> str:
    """Fenced code replaced by spaces, every other character in place,
    so a match's offset is its offset in the body."""
    out, fenced = [], False
    for line in body.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            out.append(" " * len(line))
        else:
            out.append(" " * len(line) if fenced else line)
    return "\n".join(out)


def registry_fingerprint() -> str:
    """The registry log's fingerprint, for a conditional GET's parts."""
    return file_fingerprint([Q.log_path(qapi._root())])


def message_questions(body: str, render_md: Callable[[str], str]):
    """(cards, more): the registry questions the body poses or names, in
    order of first appearance. A numbered block cards its question in any
    state; a bare reference cards it only while it is open. Unregistered
    numbers get nothing. A registry that cannot be read gives no cards."""
    offsets, pos = [], 0
    for line in body.split("\n"):
        offsets.append(pos)
        pos += len(line) + 1
    cands: list[tuple[int, int, bool]] = []  # (offset, number, bare)
    for b in question_lint.find_blocks(body):
        if b["n"] is not None:
            cands.append((offsets[b["line"] - 1], b["n"], False))
    for m in _REF.finditer(_blank_fences(body)):
        for num in _NUM.findall(m.group(1)):
            cands.append((m.start(), int(num), True))
    if not cands:
        return [], []
    try:
        docs = Q.list_questions("all", root=qapi._root())["questions"]
    except Q.QuestionError:
        return [], []
    by_n = {v["n"]: v for v in docs}
    seen: set[int] = set()
    ordered: list[dict] = []
    for _, n, bare in sorted(cands, key=lambda c: c[0]):
        v = by_n.get(n)
        if v is None or n in seen or (bare and v.get("state") != "open"):
            continue
        seen.add(n)
        ordered.append(v)
    cards = [qapi._block(v, by_n, render_md) for v in ordered[:CARD_LIMIT]]
    return cards, [v["n"] for v in ordered[CARD_LIMIT:]]
