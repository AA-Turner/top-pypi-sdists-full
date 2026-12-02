"""What the SDK shows its user, through one ``tracebloc`` logger.

Every user-facing line goes through :data:`logger`, so a notebook or an
application can quiet the SDK or route its lines to its own handlers::

    import logging
    logging.getLogger("tracebloc").setLevel(logging.WARNING)  # warnings and errors only

By default the logger has one handler that writes each line exactly as
``print`` would, to the stream ``print`` would use at that moment, so what a
user sees does not change. Lines shown with :func:`say` do not propagate, so a
root handler a user configures does not show each line twice; adding a handler
to ``tracebloc``, or setting ``propagate``, routes them on. A record a
``tracebloc.*`` module logs itself reaches the root's handlers, or Python's
last-resort handler, as it did before this logger had a handler.
"""

from __future__ import annotations

import logging
import sys
from typing import Any

LOGGER_NAME = "tracebloc"
logger = logging.getLogger(LOGGER_NAME)

#: The level a :func:`say` line needs while ``tracebloc`` has no level of its own.
#: The logger keeps none, so its modules' own loggers still inherit the root's.
DEFAULT_LEVEL = logging.INFO

#: ``extra`` keys :func:`say` and :func:`show_rich` set; other handlers may ignore them.
_END, _STDERR, _RICH = "tracebloc_end", "tracebloc_stderr", "tracebloc_rich"


class ConsoleHandler(logging.Handler):
    """Writes a :func:`say` record as ``print`` would: the message, then its
    ``end``, to ``sys.stdout`` (``sys.stderr`` when the record asks), looked up
    at write time so ``redirect_stdout`` and a notebook's capture both see it. A
    :func:`show_rich` record is printed with rich, as before.

    Any other record comes from a ``tracebloc.*`` module's own logger, and goes
    where it went before this handler existed: the root's handlers, or Python's
    last resort (WARNING and up, on stderr) when the root has none."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            if not hasattr(record, _END) and not hasattr(record, _RICH):
                if not logger.propagate:  # propagating, it reaches the root anyway
                    logging.getLogger().callHandlers(record)
                return
            stream = sys.stderr if getattr(record, _STDERR, False) else sys.stdout
            renderable = getattr(record, _RICH, None)
            if renderable is not None:
                import rich  # only when a rich line is shown: not at import

                rich.print(renderable, file=stream)
            else:
                stream.write(record.getMessage() + getattr(record, _END, "\n"))
        except Exception:  # noqa: BLE001 - logging's own contract: handleError reports it
            self.handleError(record)


def _install() -> None:
    # By marker, not class: a reloaded module (``%autoreload``) has a new class.
    if not any(getattr(handler, "_tracebloc_console", False) for handler in logger.handlers):
        handler = ConsoleHandler()
        handler._tracebloc_console = True  # type: ignore[attr-defined]
        logger.addHandler(handler)
    logger.propagate = False


_install()


def _shown(level: int) -> bool:
    if logger.disabled or logging.root.manager.disable >= level:
        return False
    return level >= (logger.level or DEFAULT_LEVEL)


def _emit(level: int, message: Any, extra: dict[str, Any]) -> None:
    if _shown(level):
        # ``_log``: the level is decided above, against ``tracebloc``'s own level
        # (or DEFAULT_LEVEL), never the root's WARNING it would inherit.
        logger._log(level, "%s", (message,), extra=extra, stacklevel=3)


def say(
    *values: Any,
    sep: str = " ",
    end: str = "\n",
    level: int = logging.INFO,
    stderr: bool = False,
) -> None:
    """Show ``values`` as ``print(*values, sep=sep, end=end)`` would, at ``level``;
    on stderr when ``stderr``."""
    _emit(level, sep.join(str(value) for value in values), {_END: end, _STDERR: stderr})


def show_rich(renderable: Any, level: int = logging.INFO) -> None:
    """Show ``renderable`` as ``rich.print`` would, at ``level``."""
    _emit(level, renderable, {_RICH: renderable})
