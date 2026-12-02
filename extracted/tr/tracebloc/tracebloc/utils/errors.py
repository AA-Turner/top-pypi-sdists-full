"""Error rendering and the login guard used by the user-facing API."""

import logging
from collections.abc import Callable
from functools import wraps
from typing import Any, Concatenate, ParamSpec, TypeVar

from termcolor import colored

from tracebloc.console.logger import say, show_rich

_P = ParamSpec("_P")
_R = TypeVar("_R")
_S = TypeVar("_S")


def format_exception(error: object) -> str:
    """Render a caught exception as ``"ExceptionType: message"``.

    User-facing error surfaces must not interpolate a bare ``{e}``:
    ``str(e)`` drops the exception class (often the most actionable
    hint), and exceptions raised without args — e.g. ``raise
    AttributeError()`` — stringify to an empty string, so the message
    renders as nothing at all (issue #163).

    Falls back to ``repr(error)`` (e.g. ``"AttributeError()"``) when the
    exception carries no message. Non-exception values pass through as
    ``str(error)`` — a few call sites surface an error *value* that may
    be a plain string rather than an exception instance (e.g. a
    validation helper that returns an error string rather than raising).

    ``str(error)`` is called defensively: a user-supplied model or loss
    object can raise from its own ``__str__``, and this helper runs on
    the very error-reporting path, so a broken ``__str__`` must not turn
    a handled error into a secondary unhandled crash. ``repr`` rarely
    raises and still names the type, so it is the fallback.
    """
    try:
        message = str(error)
    except Exception:  # noqa: BLE001 - a user object's own __str__; see the docstring
        return repr(error)
    if not isinstance(error, BaseException):
        return message
    if not message.strip():
        return repr(error)
    return f"{type(error).__name__}: {message}"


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
