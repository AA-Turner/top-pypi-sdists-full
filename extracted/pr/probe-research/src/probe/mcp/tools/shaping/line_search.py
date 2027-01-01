"""Search one text's lines: `grep` for a phrase, or `a|b|c` for any of several words."""

from __future__ import annotations

import re
from bisect import bisect_right
from collections.abc import Iterator
from dataclasses import dataclass, field
from itertools import islice

from ....sdk import errors

#: Between the words of a `grep`: `|`, or `\\|` as a basic grep spells it.
_ANY_OF = re.compile(r"\\?\|")
#: The most words one `grep` takes: each is looked for in every line.
_MAX_WORDS = 50
#: One cell of the line under a Markdown table's header: `---`, `:---:`.
_RULE_CELL = re.compile(r":?-+:?")
#: The most a section grows by to hold a table, in UTF-8 bytes: a page of the default budget still takes it whole.
_MAX_TABLE_BYTES = 3000


@dataclass(frozen=True)
class FoundLines:
    sections: list[dict]
    #: A match lies past the last section.
    has_more: bool
    #: For `a|b`: how many of the lines read hold each word as typed, then the whole string. Empty for one phrase.
    word_counts: dict[str, int] = field(default_factory=dict)


def find_lines(lines: list[str], grep: str, *, start: int, context: int, limit: int) -> FoundLines:
    """The first `limit` sections, from line `start` on, that hold `grep`: plain words in any case, never a regex,
    with `context` lines around each match, and the table they touch: a header without its rows reads as if there were
    none. A table too big for one section says where it runs (`table_lines`).

    A phrase gives one section per matching line, in the text's order. `a|b` takes turns between its words, so a
    common one never pushes a rare one off the page; the whole string as typed goes first, and a match already
    shown around another gets no section of its own. Nor does a table row whose surroundings are all shown."""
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
    page = _Page(lines, context, has_words=bool(words))
    sections = list(islice(_take_turns(hits, page), limit + 1))
    return FoundLines(
        sections=sections[:limit],
        has_more=len(sections) > limit,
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


@dataclass(frozen=True)
class _Table:
    """A Markdown table's first and last line."""

    first: int
    last: int


class _Page:
    """The sections made so far, so a table is not printed again beside every match in it or around it."""

    def __init__(self, lines: list[str], context: int, *, has_words: bool) -> None:
        self._lines = lines
        self._context = context
        self._has_words = has_words
        # No lines asked for around a match: none of its table either.
        self._tables = _find_tables(lines) if context else []
        self._printed: set[int] = set()
        self._printed_tables: set[_Table] = set()
        self._near_match: set[int] = set()

    def is_near_match(self, number: int) -> bool:
        """`a|b` only: shown around a match that had its turn."""
        return self._has_words and number in self._near_match

    def has_new_table(self, number: int) -> bool:
        return not self._printed_tables.issuperset(self._get_tables(number))

    def is_printed_row(self, number: int) -> bool:
        """A table's row, with all that would be shown around it."""
        is_row = any(table.first <= number <= table.last for table in self._get_tables(number))
        return is_row and self._printed.issuperset(self._get_near(number))

    def take_turn(self, number: int) -> None:
        self._near_match.update(self._get_near(number))

    def make_section(self, number: int) -> dict:
        near, tables = self._get_near(number), self._get_tables(number)
        first, last = self._grow(near[0], near[-1], tables)
        self._printed.update(range(first, last + 1))
        self._printed_tables.update(tables)
        text = "\n".join(self._lines[first - 1 : last])
        section = {"line": number, "line_start": first, "line_end": last, "text": text}
        cut = [table for table in tables if not self._printed.issuperset(range(table.first, table.last + 1))]
        return section | ({"table_lines": ", ".join(f"{table.first}-{table.last}" for table in cut)} if cut else {})

    def _get_near(self, number: int) -> range:
        return range(max(1, number - self._context), min(len(self._lines), number + self._context) + 1)

    def _get_tables(self, number: int) -> list[_Table]:
        """The tables a match's surroundings touch."""
        near = self._get_near(number)
        start = bisect_right(self._tables, near[0] - 1, key=lambda table: table.last)
        end = bisect_right(self._tables, near[-1], key=lambda table: table.first)
        return self._tables[start:end]

    def _get_size(self, number: int) -> int:
        """A line's bytes, its line break included."""
        return len(self._lines[number - 1].encode("utf-8", "replace")) + 1

    def _grow(self, first: int, last: int, tables: list[_Table]) -> tuple[int, int]:
        """To the ends of `tables`, the nearest rows first, up to a row already printed or past the room left."""
        if not tables:
            return first, last
        top, bottom, room = tables[0].first, tables[-1].last, _MAX_TABLE_BYTES

        def has_room(number: int) -> bool:
            return number not in self._printed and self._get_size(number) <= room

        can_go_up = can_go_down = True
        while can_go_up or can_go_down:
            if can_go_up := can_go_up and first > top and has_room(first - 1):
                first -= 1
                room -= self._get_size(first)
            if can_go_down := can_go_down and last < bottom and has_room(last + 1):
                last += 1
                room -= self._get_size(last)
        return first, last


def _take_turns(hits: list[list[int]], page: _Page) -> Iterator[dict]:
    """Each needle's next line in turn, as a section."""
    queues = [iter(numbers) for numbers in hits]
    while queues:
        for queue in list(queues):
            for number in queue:
                if page.is_near_match(number):
                    if page.has_new_table(number):  # the heading of the next table: not its turn, but not cut either
                        yield page.make_section(number)
                    continue
                if not page.is_printed_row(number):
                    yield page.make_section(number)
                page.take_turn(number)
                break
            else:
                queues.remove(queue)


def _find_tables(lines: list[str]) -> list[_Table]:
    """Every Markdown table, in order: a header, the rule under it, and the rows up to the first line without a bar."""
    tables: list[_Table] = []
    for index in range(1, len(lines)):
        is_rule = "|" in lines[index - 1] and _is_table_rule(lines[index])
        if not is_rule or (tables and index <= tables[-1].last):  # a row of dashes inside a table starts no other
            continue
        last = index
        while last + 1 < len(lines) and "|" in lines[last + 1]:
            last += 1
        tables.append(_Table(index, last + 1))
    return tables


def _is_table_rule(line: str) -> bool:
    """The line under a header, its outer bars optional: `| :--- | ---: |`, `--- | ---`. Cell by cell: one pattern for
    the whole line takes minutes on a long run of spaces."""
    text = line.strip()
    cells = text.removeprefix("|").removesuffix("|").split("|")
    return "|" in text and all(_RULE_CELL.fullmatch(cell.strip()) for cell in cells)
