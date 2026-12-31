"""How a caught exception reads in a message shown to the user."""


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
