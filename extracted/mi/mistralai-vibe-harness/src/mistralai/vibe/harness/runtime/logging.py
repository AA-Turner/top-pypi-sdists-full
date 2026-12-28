"""Module loggers that drop their events while a host replays Session code.

A host whose Session code can run again from its history (the Workflows host) sets the replay
probe once with ``set_replay_probe``. Every other host keeps the default probe, so every event is
logged. The Runtime never imports a workflow framework here.

The same host sets the Workflow code probe with ``_set_workflow_code_probe``. While it says the
caller runs in Workflow code, a log call names an error it is given with ``exc_info`` (or
``exception``) in the fields ``error_type``, ``error_message`` and ``error_stack``, and never
formats a traceback: that reads each frame's source file in the Workflow's thread, which on a
loaded worker outlasts Temporal's 2 s deadlock check.

The Runtime is a library: it never configures logging. Until the process configures structlog, an
event goes to the stdlib logger of the same name, so the host's handlers and levels decide what is
shown, and a process without logging set up shows only warnings and errors, on stderr, in
structlog's console format.

``bound_log_ids`` and ``session_log_ids`` bind the Session, Turn and Action ids that the lines
logged in their scope, and in tasks started there, carry. ``failure_error_type`` names the
``error_type`` a failure line logs, and ``error_stack`` the frames that raised an error.
"""

import logging
import os
import re
import sys
import traceback
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager, suppress
from functools import cache
from typing import Any

import structlog

from ..core import protocol as core_protocol

_SYNC_LOG_METHODS = (
    "debug",
    "info",
    "warning",
    "warn",
    "error",
    "exception",
    "critical",
    "fatal",
    "msg",
    "log",
)
_ASYNC_LOG_METHODS = frozenset(f"a{method}" for method in _SYNC_LOG_METHODS)
_SYNC_LOG_METHOD_NAMES = frozenset(_SYNC_LOG_METHODS)
_CLASS_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_.]{0,127}")
# A deep recursion must not make one log line huge.
_ERROR_STACK_FRAMES = 32


def _console_processors() -> list[Any]:
    """structlog's default console chain, except that tracebacks render without frame locals.

    A failing frame can hold a session's execution and route tokens. structlog defines
    RichTracebackFormatter even without rich, so rich itself is checked; the plain fallback has no
    locals. Keep in sync with ``console_processors`` in the Agents SDK's
    ``_internal/replay_safe_logging.py``.
    """
    from structlog import dev  # noqa: PLC0415

    try:
        # rich is optional: the Harness does not depend on it, and only checks that it is there.
        import rich  # noqa: F401, PLC0415  # pyright: ignore[reportMissingImports]
    except ImportError:
        exception_formatter = dev.plain_traceback
    else:
        exception_formatter = dev.RichTracebackFormatter(show_locals=False)
    colors = not os.environ.get("NO_COLOR") and (
        bool(os.environ.get("FORCE_COLOR")) or sys.stderr.isatty()
    )
    return [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        dev.set_exc_info,
        structlog.processors.TimeStamper(fmt="%Y-%m-%d %H:%M:%S", utc=False),
        dev.ConsoleRenderer(colors=colors, exception_formatter=exception_formatter),
    ]


# One chain for every logger, built when the first logger needs it.
_unconfigured_processors = cache(_console_processors)

# Set by `print_every_event_until_configured()`, for a host's debug mode.
_print_every_event = False


class _StderrPrintLogger:
    def msg(self, message: str) -> None:
        stream = sys.stderr
        if stream is None:
            return
        structlog.PrintLogger(file=stream).msg(message)

    log = debug = info = warn = warning = msg
    fatal = failure = err = error = critical = exception = msg


_STDERR_PRINT_LOGGER = _StderrPrintLogger()


def print_every_event_until_configured() -> None:
    """Make the Runtime's loggers print every event to stderr while structlog is unconfigured.

    A host calls this once, for its debug mode. It changes only these loggers, not the root logger
    or structlog's configuration, and a later ``structlog.configure()`` still applies.
    """
    global _print_every_event
    _print_every_event = True


def _never() -> bool:
    return False


_replay_probe: Callable[[], bool] = _never


def set_replay_probe(probe: Callable[[], bool]) -> None:
    """Set the function that says whether the caller runs in code that is replaying.

    The probe runs at each log call, so it must be cheap, must not raise, and must return
    ``False`` outside replayed code.
    """
    global _replay_probe
    _replay_probe = probe


_workflow_code_probe: Callable[[], bool] = _never


def _set_workflow_code_probe(probe: Callable[[], bool]) -> None:
    """Set the function that says whether the caller runs in Workflow code.

    The probe runs at each log call, so it must be cheap, must not raise, and must return
    ``False`` outside Workflow code, in Activities too: there a line keeps its ``exc_info``.
    """
    global _workflow_code_probe
    _workflow_code_probe = probe


def workflow_code_runs() -> bool:
    """Whether the caller runs in Workflow code, as the Workflow code probe says."""
    return _workflow_code_probe()


def replaying() -> bool:
    """Whether the caller runs in Session code that is replaying, as the replay probe says.

    Code that records a metric in Session code reads it, so a replay does not count again.
    """
    return _replay_probe()


def _replay_checked_method(
    target: Callable[[], Any], method: str, *, during_replay: bool = False
) -> Callable[..., Any]:
    """Return the ``method`` of the logger ``target()`` gives, which asks the replay probe each time
    it is called, unless ``during_replay`` keeps its events while code replays.

    A caller can keep the method (store it, or pass it as a callback) while code replays, and
    call it later for new work. So the probe runs when the method is called, not when it is
    looked up.
    """
    if method in _ASYNC_LOG_METHODS:

        async def alog(*args: Any, **kwargs: Any) -> Any:
            if not during_replay and _replay_probe():
                return None
            if _workflow_code_probe():
                called, kwargs = _without_traceback(method, kwargs)
                return await getattr(target(), called)(*args, **kwargs)
            return await getattr(target(), method)(*args, **kwargs)

        return alog

    def log(*args: Any, **kwargs: Any) -> Any:
        if not during_replay and _replay_probe():
            return None
        if _workflow_code_probe():
            called, kwargs = _without_traceback(method, kwargs)
            return getattr(target(), called)(*args, **kwargs)
        return getattr(target(), method)(*args, **kwargs)

    return log


# `_without_traceback` and the functions it calls keep in sync with the same functions in the Agents
# SDK's `_internal/replay_safe_logging.py`.
_EXCEPTION_METHODS = {"exception": "error", "aexception": "aerror"}


def _without_traceback(method: str, kwargs: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """The method and fields of a Workflow code log call, with the error its ``exc_info`` names
    (``exception`` names the one being handled) in error fields, and no ``exc_info``.

    A field the caller names itself (``error_type``, ``error_message`` or ``error_stack``) keeps
    the caller's value.
    """
    exc_info = kwargs.pop("exc_info", method in _EXCEPTION_METHODS)
    error = _logged_error(exc_info)
    if error is not None:
        kwargs = {**_error_fields(error), **kwargs}
    return _EXCEPTION_METHODS.get(method, method), kwargs


def _logged_error(exc_info: object) -> BaseException | None:
    # structlog takes an error, an exc_info tuple, or a true value for the error being handled.
    if isinstance(exc_info, BaseException):
        return exc_info
    if (
        isinstance(exc_info, tuple)
        and len(exc_info) == 3
        and isinstance(exc_info[1], BaseException)
    ):
        return exc_info[1]
    return sys.exc_info()[1] if exc_info else None


class _ReplaySafeLogger:
    """A structlog logger that follows the host's logging configuration, drops its events while
    the replay probe says Session code replays, and names an error without formatting a traceback
    while the Workflow code probe says the caller runs in Workflow code.

    Once the process has configured structlog, events follow that configuration. Until then, they
    go through the stdlib logger of the same name, and never reach structlog's default stdout
    output. When the host calls ``print_every_event_until_configured()``, events at every level are
    rendered with the console chain to stderr until the process configures structlog. This logger
    applies, to itself only, the configuration that importing the Agents SDK once set for the whole
    process: the console chain without frame locals and a floor at INFO. The host owns the
    process-wide logging configuration, so this logger only reads it.

    The probe runs when a log method is called, also for a method kept from an earlier lookup. A
    logger asked with ``during_replay``, which only the Runtime has, keeps its events while code
    replays.
    ``bind``, ``new``, ``unbind`` and ``try_unbind`` return a ``_ReplaySafeLogger`` with the new
    bound values, so a derived logger keeps both rules. Every other attribute is the target
    logger's. Keep in sync with ``_ReplaySafeLogger`` in the Agents SDK's
    ``_internal/replay_safe_logging.py``, which its Harness-free packages use.
    """

    def __init__(
        self, name: str, context: dict[str, Any] | None = None, *, during_replay: bool = False
    ) -> None:
        self._name = name
        self._context = context or {}
        self._during_replay = during_replay
        self._structlog = structlog.get_logger(name)
        self._unconfigured = structlog.wrap_logger(
            logging.getLogger(name),
            processors=_unconfigured_processors(),
            wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
            context_class=dict,
        )
        self._debug_unconfigured = structlog.wrap_logger(
            _STDERR_PRINT_LOGGER,
            processors=_unconfigured_processors(),
            wrapper_class=structlog.make_filtering_bound_logger(logging.NOTSET),
            context_class=dict,
        )

    def _target(self) -> Any:
        if structlog.is_configured():
            target = self._structlog
        elif _print_every_event:
            target = self._debug_unconfigured
        else:
            target = self._unconfigured
        return target.bind(**self._context) if self._context else target

    def bind(self, **new_values: Any) -> "_ReplaySafeLogger":
        return _ReplaySafeLogger(
            self._name, {**self._context, **new_values}, during_replay=self._during_replay
        )

    def new(self, **new_values: Any) -> "_ReplaySafeLogger":
        return _ReplaySafeLogger(self._name, dict(new_values), during_replay=self._during_replay)

    def unbind(self, *keys: str) -> "_ReplaySafeLogger":
        context = dict(self._context)
        for key in keys:
            # A missing key raises KeyError, as structlog's `unbind` does.
            del context[key]
        return _ReplaySafeLogger(self._name, context, during_replay=self._during_replay)

    def try_unbind(self, *keys: str) -> "_ReplaySafeLogger":
        return _ReplaySafeLogger(
            self._name,
            {key: value for key, value in self._context.items() if key not in keys},
            during_replay=self._during_replay,
        )

    def __getattr__(self, attribute: str) -> Any:
        if attribute.startswith("_"):
            # Private lookups (copy, pickle, half-built instances) must not reach the target.
            raise AttributeError(attribute)
        if attribute in _SYNC_LOG_METHOD_NAMES or attribute in _ASYNC_LOG_METHODS:
            return _replay_checked_method(
                self._target, attribute, during_replay=self._during_replay
            )
        return getattr(self._target(), attribute)


def get_logger(name: str, *, during_replay: bool = False) -> Any:
    """Return a structlog logger for ``name`` that drops its events while Session code replays.

    ``during_replay`` keeps them: for a diagnostic that matters most in a replay, which logs it
    again each time the code replays.
    """
    return _ReplaySafeLogger(name, during_replay=during_replay)


@contextmanager
def bound_log_ids(**ids: str | None) -> Iterator[None]:
    """Bind the ids that log lines emitted here, and in tasks started here, carry.

    A ``None`` id hides the outer value (structlog omits Ellipsis values). The outer ids
    return on exit, and contextvars keep other tasks apart.
    """
    tokens = structlog.contextvars.bind_contextvars(
        **{key: ... if value is None else value for key, value in ids.items()}
    )
    try:
        yield
    finally:
        # A dead Workflow run's coroutine can be closed by the garbage collector inside
        # another run's context; that context's ids are not this scope's to restore.
        for key, token in tokens.items():
            with suppress(ValueError):
                structlog.contextvars.reset_contextvars(**{key: token})


def session_log_ids(
    session_id: str | None, turn_id: str | None = None
) -> AbstractContextManager[None]:
    """Bind a Session's ids, hiding the Turn and Action ids of a Session that started it."""
    return bound_log_ids(session_id=session_id, turn_id=turn_id, action_id=None)


def failure_error_type(error: core_protocol.ProtocolError) -> str:
    """The ``error_type`` a failure line logs: the class name of the error that caused it.

    A capability that raised names its error's class in ``details["error_type"]``. A failure
    returned without one, or whose value is not shaped like a class name, logs its code, or the
    failure's class when its code is empty: a capability can return any details, and its data
    must not reach this field.
    """
    details = error.details
    error_type = details.get("error_type") if isinstance(details, dict) else None
    if isinstance(error_type, str) and _CLASS_NAME.fullmatch(error_type):
        return error_type
    return error.code or type(error).__name__


def error_stack(error: BaseException) -> str:
    """Return where ``error`` was raised, one ``file:line in function`` frame per line, then, after
    a ``caused by:`` line each, the frames of each error it was raised ``from``, directly or not,
    that has frames: the fault is often there, such as in a hook's own code.

    It holds no message, source line or local: a message can echo a tool's arguments, a URL or a
    path, and a renderer given live frames (Rich's ``show_locals``) would print the locals. A
    frame whose filename names no file, such as code compiled from a string, shows ``<dynamic>``:
    whoever compiled it chose that name, and it can hold anything. Each part keeps only its
    innermost ``_ERROR_STACK_FRAMES`` frames, and source files are never read. A Workflow code log
    line also carries ``error_message``, in place of the ``exception`` field that already carried
    the messages.
    """
    return _error_chain(error)[1]


def _frame_lines(frames: traceback.StackSummary) -> str:
    return "\n".join(
        f"{_frame_file(frame.filename)}:{frame.lineno} in {frame.name}" for frame in frames
    )


def _frame_file(filename: str) -> str:
    return filename if os.path.isfile(filename) else "<dynamic>"


def _error_fields(error: BaseException) -> dict[str, str]:
    """The fields that name ``error`` on a Workflow code log line, in place of ``exc_info``.

    ``error_type`` is its class name. ``error_message`` is the ``format_exception_only`` text of
    the error and of each cause or context it chains to, outer first (a traceback prints them
    root first). ``error_stack`` is :func:`error_stack`, from the same walk of the chain.

    These fields read no source file, where a renderer given ``exc_info`` reads each frame's
    source line in the Workflow's thread (Rich also highlights it).
    """
    messages, stack = _error_chain(error)
    return {"error_type": type(error).__name__, "error_message": messages, "error_stack": stack}


def _error_chain(error: BaseException) -> tuple[str, str]:
    """The ``error_message`` and ``error_stack`` of ``error``, from one walk of its chain."""
    # `limit` and `lookup_lines` reach every link: no link reads a source line. The links follow
    # a traceback's chain, the cause, else the context unless it is suppressed, and end at an
    # error already seen.
    messages: list[str] = []
    stacks: list[str] = []
    link: traceback.TracebackException | None = traceback.TracebackException(
        type(error),
        error,
        error.__traceback__,
        limit=-_ERROR_STACK_FRAMES,
        lookup_lines=False,
        compact=True,
    )
    raised_from = True
    while link is not None:
        messages.append("".join(link.format_exception_only()).rstrip("\n"))
        if raised_from and link.stack:
            stacks.append(_frame_lines(link.stack))
        raised_from = raised_from and link.__cause__ is not None
        link = link.__cause__ or link.__context__
    return "\n".join(messages), "\ncaused by:\n".join(stacks)


__all__ = [
    "bound_log_ids",
    "error_stack",
    "failure_error_type",
    "get_logger",
    "print_every_event_until_configured",
    "replaying",
    "session_log_ids",
    "set_replay_probe",
]
