"""PythonFile: which lines of a whole `.py` file are code alone. Python writes a key only in a string, a comment or a long
number, so a statement with none of them holds none, whatever its variables are called."""

from __future__ import annotations

import ast
import bisect
import builtins
import io
import itertools
import re
import tokenize
from collections.abc import Callable, Sequence

from probe.generated.units import BYTES_PER_MIB

#: A bigger file is not parsed.
MAX_PYTHON_BYTES = BYTES_PER_MIB
#: A name, brackets or signs before it or not. The scanner cuts `token==gap_id` at its first `=`.
_NAME = re.compile(r"[=(\[{~+\-]*(?<!\w)[^\W\d]")
#: A longer number can be a key itself (`SIGNING_KEY = 0x9f86...`).
_MAX_NUMBER_LENGTH = 15
#: What a statement can nest by. A comma, a colon and a comparison only repeat.
_NESTS = re.compile(r"\b(?:not|lambda|if|await|yield)\b|<<|>>|[^\w\s,:=<>]")
_F_STRING = re.compile(r"[rR]?[fF]")
#: `ast.parse` calls itself for each level, and past the end of its thread's stack the process dies. The least that did
#: on a 1 MB stack, in Python 3.10 to 3.14, was 2,636 of these (a `lambda` each). A bracket takes as much as six.
_MAX_NESTS = 300
_MAX_BRACKETS = 50
#: An escape in a string: an unknown one (`"\d"`) makes Python warn. Outside a string `?` parses no better than `\`.
_ESCAPE = re.compile(r"\\(?:N\{[\w -]+\}|[^\n{}]|(?=[{}]))")
#: What stands between two statements, or two lines of one.
_BETWEEN = frozenset({tokenize.NL, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER})


class PythonFile:
    """``load`` reads the file, once and only when a hit asks. ``numbers``: the line of the file that each line of the
    scanned text is, for a diff's piece (from inside a long string, one can look like code); None when it is the file."""

    def __init__(self, load: Callable[[], bytes | bytearray | None], numbers: Sequence[int] | None = None) -> None:
        self._load = load
        self._numbers = numbers
        self._scanned: list[str] = []
        self._starts: list[int] = []
        self._lines: list[str] = []
        self._code_lines: frozenset[int] | None = None

    def is_code(self, scanned: str, start: int, end: int) -> bool:
        """Does ``scanned[start:end]`` begin with a name, in a statement of this file that holds no key? False when that
        cannot be told. Always asked of the same ``scanned``."""
        if self._code_lines is None:
            self._read(scanned)
        if not self._code_lines or _NAME.match(scanned, start) is None:
            return False
        at = bisect.bisect_right(self._starts, start) - 1
        line = self._scanned[at]
        number = at + 1 if self._numbers is None else self._numbers[at]
        is_on_line = end <= self._starts[at] + len(line)
        return is_on_line and number in self._code_lines and self._lines[number - 1] == line

    def _read(self, scanned: str) -> None:
        self._scanned = scanned.split("\n")
        self._starts = [0, *itertools.accumulate(len(line) + 1 for line in self._scanned)]
        raw = self._load()
        try:
            text = "" if raw is None or len(raw) > MAX_PYTHON_BYTES else bytes(raw).decode()
            self._lines, self._code_lines = text.split("\n"), _find_code_lines(text.removeprefix("\ufeff"))
        except (SyntaxError, ValueError, RecursionError, MemoryError, SystemError, tokenize.TokenError):
            self._code_lines = frozenset()  # not this Python's: a newer f-string can read as text outside it


def _find_code_lines(text: str) -> frozenset[int]:
    """The 1-based lines of each statement with no string, comment or long number, and no name the file never defines: one
    of those can be a key pasted without its quotes (`API_KEY = wJalr/K7MD`). Raises when the file cannot be parsed, or
    not safely."""
    source = _ESCAPE.sub("?", text.replace("\r\n", "\n"))
    if "\r" in source:
        raise ValueError("a line break of its own to Python, not to git")
    statements = _list_statements(source)  # first: it refuses what must not be parsed
    undefined = _find_undefined_names(source)
    return frozenset(itertools.chain.from_iterable(lines for lines, names in statements if undefined.isdisjoint(names)))


def _list_statements(source: str) -> list[tuple[range, set[str]]]:
    """The lines and names of each statement with no string, comment or long number. Raises for one that nests too deep."""
    statements: list[tuple[range, set[str]]] = []
    first, is_code, names, n_elif = 0, True, set(), 0
    nesting, before = _Nesting(), None
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.NEWLINE:
            if first and is_code:
                statements.append((range(first, token.start[0] + 1), names))
            first, is_code, names, nesting = 0, True, set(), _Nesting()
        elif token.type not in _BETWEEN and (first or token.type != tokenize.COMMENT):
            first = first or token.start[0]
            is_code = is_code and not _can_hold_key(token)
            nesting.add(token)
            if token.type == tokenize.NAME:
                names.add(token.string)
                n_elif += token.string == "elif"  # one inside the other to the parser, each a statement here
                if before is not None and before.type == tokenize.NUMBER and before.end == token.start:
                    raise ValueError("`1or 2`: Python warns of it")
            if n_elif > _MAX_NESTS:
                raise ValueError("too many `elif`")
        before = token
    return statements


class _Nesting:
    """How deep one statement may nest: every sign and word that can, side by side or not."""

    def __init__(self) -> None:
        self._count = self._brackets = 0

    def add(self, token: tokenize.TokenInfo) -> None:
        """Raises past what is safe to parse. Before 3.12 an f-string is one token, its code inside."""
        is_f_string = token.type == tokenize.STRING and _F_STRING.match(token.string) is not None
        if not is_f_string and token.type not in (tokenize.OP, tokenize.NAME):
            return
        for found in _NESTS.findall(token.string):
            is_closing = found in ")]}"
            self._count += not is_closing
            self._brackets += (found in "([{") - is_closing
            if self._count > _MAX_NESTS or self._brackets > _MAX_BRACKETS:
                raise ValueError("too deep to parse")


def _can_hold_key(token: tokenize.TokenInfo) -> bool:
    if token.type == tokenize.NUMBER:
        return len(token.string) > _MAX_NUMBER_LENGTH
    # `STRING`, and `FSTRING_START` and its like from 3.12 on.
    return token.type == tokenize.COMMENT or "STRING" in tokenize.tok_name[token.type]


def _find_undefined_names(source: str) -> set[str]:
    tree = ast.parse(source)
    used: set[str] = set()
    defined = set(dir(builtins))
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            (used if isinstance(node.ctx, ast.Load) else defined).add(node.id)
        elif isinstance(node, ast.alias):
            defined.add((node.asname or node.name).split(".")[0])
        elif not isinstance(node, ast.keyword):  # a function, a class, an argument, `except ... as`, a `match` name
            names = (getattr(node, key, None) for key in ("name", "arg", "rest"))
            defined.update(name for name in names if isinstance(name, str))
    return used - defined
