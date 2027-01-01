"""Wrapper module for pypred that provides a fixed Predicate class.

This module should be used instead of importing directly from pypred.

This patch fixes an issue where pypred creates excessive logs of being unable
to write a file when run in an environment with no write access is given.

https://rasahq.atlassian.net/browse/ATO-1925

The solution is based on https://github.com/FreeCAD/FreeCAD/issues/6315

pypred builds a new lexer and parser for every `Predicate`. Without table files,
ply builds the parser tables again each time, and that cost was paid for every
flow guard and condition on the event loop. The patch therefore also keeps one
parser per thread and gives each `Predicate` a copy of one cached lexer.
"""

import logging
import threading
from typing import Any, Dict, Tuple

import ply.yacc
import pypred.parser
import pypred.predicate
from pypred import Predicate as OriginalPredicate  # noqa: TID251

# Store the original yacc function
_original_yacc = ply.yacc.yacc

# Create a logger that suppresses warnings to avoid yacc table file version warnings
_yacc_logger = logging.getLogger("ply.yacc")
_yacc_logger.setLevel(logging.ERROR)


def patched_yacc(*args: Any, **kwargs: Any) -> Any:
    # Disable generation of debug ('parser.out') and table
    # cache ('parsetab.py'), as it requires a writable location.
    kwargs["write_tables"] = False
    kwargs["module"] = pypred.parser
    # Suppress yacc warnings by using a logger that only shows errors
    kwargs["errorlog"] = _yacc_logger
    # CVE-2025-56005: ply unpickles `picklefile`, so never load one.
    kwargs["picklefile"] = None
    return _original_yacc(*args, **kwargs)


# One parser per thread: a ply parser keeps its parse state on itself.
_parsers = threading.local()


def cached_yacc(*args: Any, **kwargs: Any) -> Any:
    """Returns this thread's parser, building it on the first call.

    With table files disabled, building a parser recomputes the whole LALR
    table, which takes milliseconds. Reusing the parser is safe: pypred gives
    each `Predicate` fresh `errors` lists, and ply resets its parse stacks on
    every `parse` call.
    """
    if args:
        return patched_yacc(*args, **kwargs)

    parsers = _thread_parsers()
    key = tuple(sorted(kwargs.items()))
    if key not in parsers:
        parsers[key] = patched_yacc(**kwargs)
    return parsers[key]


def _thread_parsers() -> Dict[Tuple[Any, ...], Any]:
    try:
        return _parsers.by_kwargs
    except AttributeError:
        _parsers.by_kwargs = {}
        return _parsers.by_kwargs


# Built once at import: compiling the lexer rules takes about 0.3 ms.
_lexer_template = pypred.parser.get_lexer()


def cloned_lexer() -> Any:
    """Returns a copy of one cached pypred lexer, with its own `errors` list.

    Building a lexer compiles its rules again. A clone shares the compiled rules
    but has its own input and position, so it is safe to use alongside other
    clones; pypred's lexer uses no lexer states, the only state clones share.
    """
    lexer = _lexer_template.clone()
    lexer.errors = []
    return lexer


def _release_parser_input() -> None:
    """Drops this thread's parser references to the text it parsed last.

    A rendered condition can contain slot values. Without this, the cached
    parser would keep the last one, its tokens and its syntax errors alive until
    the next parse.
    """
    for parser in _thread_parsers().values():
        parser.lexer = None
        # A bound `lexer.token`, which keeps the lexer and its input alive.
        parser.token = None
        parser.symstack = None
        # Syntax errors hold token values. The `Predicate` keeps its own
        # reference to this list, and pypred sets a new one before each parse.
        parser.errors = []


# Apply the patches. Only pypred's own `get_lexer` is replaced: `ply.lex.lex`
# builds a lexer from the calling module, so replacing it would break other users.
ply.yacc.yacc = cached_yacc
pypred.predicate.get_lexer = cloned_lexer


class Predicate(OriginalPredicate):
    """pypred's `Predicate` with the patched lexer and parser of this module."""

    def __init__(self, predicate: str, debug: int = 0) -> None:
        try:
            super().__init__(predicate, debug=debug)
        finally:
            _release_parser_input()
