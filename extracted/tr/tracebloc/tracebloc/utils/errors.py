"""Error rendering and the login guard used by the user-facing API."""

import logging
from collections.abc import Callable
from functools import wraps
from typing import Any, Concatenate, ParamSpec, TypeVar

from termcolor import colored

from tracebloc.console.exception_text import format_exception as format_exception
from tracebloc.console.logger import say, show_rich

_P = ParamSpec("_P")
_R = TypeVar("_R")
_S = TypeVar("_S")


def require_login(
    func: Callable[Concatenate[_S, _P], _R],
) -> Callable[Concatenate[_S, _P], _R | None]:
    """
    Decorator can be used for User class to check if user has logged in.
    """

    @wraps(func)
    def wrapper(self: _S, *args: _P.args, **kwargs: _P.kwargs) -> _R | None:
        token = getattr(self, "_User__token", "")
        if token == "" or token is None:
            text = colored(
                "You are not logged in. Please go back to ‘1. Connect to Tracebloc’ and proceed with logging in.",
                "red",
            )
            say(text, "\n", level=logging.ERROR)
            return
        return func(self, *args, **kwargs)

    return wrapper


def print_error(
    text: str, color: str = "red", docs_print: bool = False, **kwargs: Any
) -> None:
    """Show ``text`` in ``color``, then its docs link when ``docs_print``: a
    yellow line is a warning, any other an error."""
    level = logging.WARNING if color == "yellow" else logging.ERROR
    text = colored(text=text, color=color)
    say(text, "\n", level=level)
    if docs_print:
        show_rich(kwargs["docs"], level=level)
