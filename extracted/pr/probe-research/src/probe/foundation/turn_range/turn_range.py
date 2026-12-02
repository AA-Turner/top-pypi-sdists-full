"""A branch's turns as a person writes them, `"a-b"` (`b` excluded), `"a-"` or `"a"`: one parse for the MCP
`episodes` view `branch` and `probe episodes branch --turns`; and the outline an episode read cuts text to."""

from __future__ import annotations

import re

#: An episode's outline: each message's text cut to this many characters (plan D11); 0 reads it whole.
OUTLINE_CHARS = 300
#: Longer is never a range; the cap keeps a bad one cheap to refuse.
_MAX_CHARS = 32
_TURN_RANGE = re.compile(r"(\d+)(?:\s*(-)\s*(\d*))?")


def parse_turn_range(text: str) -> tuple[int, int | None]:
    """``(start, end)`` for `get_branch_turns`: `"3-7"` is turns 3 to 6, `"3-"` from 3 on (the server's window),
    `"3"` turn 3 alone. Raises ValueError with a sentence naming the form."""
    value = (text or "").strip()
    match = _TURN_RANGE.fullmatch(value) if len(value) <= _MAX_CHARS else None
    if not match:
        raise ValueError(f'turns is "a-b" (b excluded), "a-" or "a", turn numbers from 0; got {text!r}')
    start = int(match.group(1))
    if not match.group(2):
        return start, start + 1
    end = int(match.group(3)) if match.group(3) else None
    if end is not None and end <= start:
        raise ValueError(f"turns {text!r}: the end comes after the start (b is excluded)")
    return start, end
