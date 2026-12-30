"""Search one text's lines: `grep` for a phrase, or `a|b|c` for any of several words."""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from itertools import islice

from ....sdk import errors

#: Between the words of a `grep`: `|`, or `\\|` as a basic grep spells it.
_ANY_OF = re.compile(r"\\?\|")
#: The most words one `grep` takes: each is looked for in every line.
_MAX_WORDS = 50


@dataclass(frozen=True)
class FoundLines:
    sections: list[dict]
    #: A match lies past the last section.
    has_more: bool
    #: For `a|b`: how many of the lines read hold each word as typed, then the whole string. Empty for one phrase.
    word_counts: dict[str, int] = field(default_factory=dict)


def find_lines(lines: list[str], grep: str, *, start: int, context: int, limit: int) -> FoundLines:
    """The first `limit` sections, from line `start` on, that hold `grep`: plain words in any case, never a regex,
    with `context` lines around each match.

    A phrase gives one section per matching line, in the text's order. `a|b` takes turns between its words, so a
    common one never pushes a rare one off the page; the whole string as typed goes first, and a match already
    shown around another gets no section of its own."""
    words = _split_words(grep)
    is_over = len(words) > _MAX_WORDS  # a long table row, or a list of words: only a row is there as typed
    if is_over:
        words = {}
    needles = [grep.lower(), *words]
    hits: list[list[int]] = [[] for _ in needles]
    for number, line in enumerate(islice(lines, start - 1, None), start=start):
        text = line.lower()
        for needle, numbers in zip(needles, hits, strict=True):
            if needle in text:
                numbers.append(number)
    if is_over and not hits[0]:
        raise errors.ValidationError(f"grep takes at most {_MAX_WORDS} words between `|`", status=422)
    # One match past the last section is all it takes to know there is more.
    matches = list(islice(_take_turns(hits, reach=context if words else 0), limit + 1))
    return FoundLines(
        sections=[_make_section(lines, number, context) for number in matches[:limit]],
        has_more=len(matches) > limit,
        word_counts=_count_words(grep, words, hits),
    )


def _split_words(grep: str) -> dict[str, str]:
    """The words of `a|b` or `(a|b)`, lower case -> as typed: one for `NaN|nan`. Empty for a phrase, a lone `|` beside
    one word included."""
    grep = grep.strip()
    if grep[:1] == "(" and grep[-1:] == ")" and not set("()") & set(grep[1:-1]):
        grep = grep[1:-1]
    typed = [word for word in map(str.strip, _ANY_OF.split(grep)) if word]
    words: dict[str, str] = {}
    for word in typed:
        words.setdefault(word.lower(), word)
    return words if len(typed) > 1 else {}


def _count_words(grep: str, words: dict[str, str], hits: list[list[int]]) -> dict[str, int]:
    """Lines per word, then for the whole string: a table row or a shell pipe that is not there says 0."""
    if not words:
        return {}
    counts = {word: len(numbers) for word, numbers in zip(words.values(), hits[1:], strict=True)}
    return counts | {grep: len(hits[0])}


def _take_turns(hits: list[list[int]], *, reach: int) -> Iterator[int]:
    """Each needle's next line in turn, leaving out lines within `reach` of one already taken."""
    queues = [iter(numbers) for numbers in hits]
    shown: set[int] = set()
    while queues:
        for queue in list(queues):
            number = next((number for number in queue if number not in shown), None)
            if number is None:
                queues.remove(queue)
                continue
            shown.update(range(number - reach, number + reach + 1))
            yield number


def _make_section(lines: list[str], number: int, context: int) -> dict:
    first, last = max(1, number - context), min(len(lines), number + context)
    return {"line": number, "line_start": first, "line_end": last, "text": "\n".join(lines[first - 1 : last])}
