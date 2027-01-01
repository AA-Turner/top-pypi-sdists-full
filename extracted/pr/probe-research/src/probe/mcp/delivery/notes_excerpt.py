"""How much of an entity's note its card and summary carry: all of it when the answer has room, else both ends.

A note grows at its end, so its first lines alone read as the conclusion after it has changed. Why both ends: DESIGN.md.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, NamedTuple

from ...foundation.token_budget.token_budget import Budget, count_tokens, serialize

#: A note at the server's default cap rides whole: 1,000 tokens at 5 characters each and 5% of room
#: (research-os `app/core/http/limits.py`). Older notes, and a team with a raised cap, can be longer.
WHOLE_NOTE_CHARS = 5_250
#: What a card shows of a longer note however little room there is.
MIN_NOTE_CHARS = 1_200
#: ...and what a long summary's first part shows of it before it leaves the note out.
LEAST_NOTE_CHARS = 300
_JOIN_TOKENS = 4


def make_notes_excerpt(text: str | None) -> dict | None:
    """The `{text, truncated, total_chars?, read_all?}` block a card carries, or None when there is no note: a `notes`
    key with no text would read as "this has notes"."""
    return make_shorter_excerpt({"text": text, "truncated": False}, WHOLE_NOTE_CHARS) if text else None


def make_shorter_excerpt(excerpt: dict, limit: int) -> dict:
    """`excerpt` with at most `limit` characters of its note, at most `WHOLE_NOTE_CHARS`. Shortening one that is
    already short of the whole note gives the same block as shortening the note itself."""
    text = excerpt["text"]
    if len(text) <= limit:
        return excerpt
    total = excerpt.get("total_chars", len(text))
    return {
        "text": join_both_ends(text, limit, left_out=total - limit),
        "truncated": True,
        "total_chars": total,
        "read_all": 'view="notes"',
    }


def join_both_ends(text: str, limit: int, *, left_out: int) -> str:
    """The first and last halves of `limit` characters of `text`, with how much is missing said between them."""
    end = limit // 2
    return f"{text[:limit - end]}\n[... {left_out:,} characters left out here ...]\n{text[len(text) - end:]}"


def get_notes(payload: dict) -> Any:
    data = payload.get("data")
    return data.get("notes") if isinstance(data, dict) else None


def fit_notes(payload: dict, fits: Callable[[dict], bool], *, at_least: int = MIN_NOTE_CHARS) -> dict:
    """`payload` with as much of its notes excerpt as `fits`, never under `at_least` characters; unchanged when it
    carries none. The caller checks the result: at the least it may still not fit."""
    excerpt = get_notes(payload)
    if not isinstance(excerpt, dict) or "truncated" not in excerpt or fits(payload):  # a requested note says no `truncated`
        return payload

    def with_limit(limit: int) -> dict:
        return {**payload, "data": {**payload["data"], "notes": make_shorter_excerpt(excerpt, limit)}}

    low, high = at_least, WHOLE_NOTE_CHARS
    best = with_limit(low)
    if not fits(best):
        return best
    while low + 1 < high:
        middle = (low + high) // 2
        if fits(candidate := with_limit(middle)):
            best, low = candidate, middle
        else:
            high = middle
    return best


class Size(NamedTuple):
    """What JSON costs against a `Budget`, which limits both; or the room left of one."""

    tokens: int
    bytes: int

    def is_within(self, limit: Size) -> bool:
        return self.tokens <= limit.tokens and self.bytes <= limit.bytes


def measure(value: Any) -> Size:
    text = serialize(value)
    return Size(count_tokens(text), len(text.encode("utf-8")))


def get_room(budget: Budget, page: dict) -> Size:
    used = measure(page)
    return Size(budget.token_limit - used.tokens, budget.byte_limit - used.bytes)


def make_longer_notes(rows: list[dict], longest: list[Any], room: Size) -> list[dict]:
    """`rows`, each carrying its shortest excerpt, with `room` shared among their `longest` ones: equally, the shortest
    first, so what one does not need goes to the next."""
    shared = list(rows)
    cut = [at for at, row in enumerate(rows) if isinstance(longest[at], dict) and get_notes(row) != longest[at]]
    cut.sort(key=lambda at: len(longest[at]["text"]))
    for position, at in enumerate(cut):
        waiting, before = len(cut) - position, measure(rows[at])
        # A few tokens stay free: text joined to its neighbours can count one or two more than text on its own.
        limit = Size(before.tokens + room.tokens // waiting - _JOIN_TOKENS, before.bytes + room.bytes // waiting)
        longer = {**rows[at], "data": {**rows[at]["data"], "notes": longest[at]}}
        longer = fit_notes(longer, lambda candidate: measure(candidate).is_within(limit))
        after = measure(longer)
        if after.is_within(limit):  # a note just over the shortest form costs less whole: no marker, no way to read on
            shared[at] = longer
            room = Size(room.tokens - after.tokens + before.tokens, room.bytes - after.bytes + before.bytes)
    return shared
