"""Module loggers for the session client and Session wire packages that skip replayed Workflow code.

These packages must import without the Harness (``vibe-cli-workflows`` imports them from Workflow
code with a released Harness), so they cannot use ``mistralai.vibe.harness.runtime.logging``. This
logger applies the same rule, and reads Temporal only when the process has already imported it:
it never imports Temporal itself.

The SDK is a library: it never configures logging. Until the process configures structlog, an
event goes to the stdlib logger of the same name, so the host's handlers and levels decide what is
shown, and a process without logging set up shows only warnings and errors, on stderr, in
structlog's console format without frame locals.
"""

import logging
import os
import sys
from collections.abc import Callable
from functools import cache
from typing import Any

import structlog

# The SDK reads structlog's context, the attributes its host bound, only through this module.
from structlog.contextvars import get_contextvars

_SYNC_LOG_METHODS = frozenset(
    {"debug", "info", "warning", "warn", "error", "exception", "critical", "fatal", "msg", "log"}
)
_ASYNC_LOG_METHODS = frozenset(f"a{method}" for method in _SYNC_LOG_METHODS)


def workflow_code_replays() -> bool:
    """Return whether the caller runs inside Workflow code that is replaying its history.

    ``False`` when Temporal is not imported, outside Workflow code, and in a query or an Update
    validator that runs during a replay (new work, so its logs show). Never raises.
    """
    workflow = sys.modules.get("temporalio.workflow")
    if workflow is None:
        return False
    try:
        return bool(workflow.in_workflow() and workflow.unsafe.is_replaying_history_events())
    except Exception:  # noqa: BLE001 - a module still being imported, or a faked in_workflow() with no event loop.
        return False


def _replay_checked_method(target: Callable[[], Any], method: str) -> Callable[..., Any]:
    """Return the ``method`` of the logger ``target()`` gives, which checks for a replay each time it is called.

    A caller can keep the method (store it, or pass it as a callback) while Workflow code
    replays, and call it later for new work. So the check runs when the method is called, not
    when it is looked up.
    """
    if method in _ASYNC_LOG_METHODS:

        async def alog(*args: Any, **kwargs: Any) -> Any:
            if workflow_code_replays():
                return None
            return await getattr(target(), method)(*args, **kwargs)

        return alog

    def log(*args: Any, **kwargs: Any) -> Any:
        if workflow_code_replays():
            return None
        return getattr(target(), method)(*args, **kwargs)

    return log


def console_processors() -> list[Any]:
    """structlog's default console chain, except that tracebacks render without frame locals.

    During a cancelled turn, the frames hold the session's execution and route tokens.
    structlog defines RichTracebackFormatter even without rich, so rich itself is checked; the plain
    fallback has no locals. Keep in sync with ``_console_processors`` in the Harness's ``runtime/logging.py``.
    """
    from structlog import dev  # noqa: PLC0415

    try:
        import rich  # noqa: F401, PLC0415 — presence check; the formatter renders through it
    except ImportError:
        exception_formatter = dev.plain_traceback
    else:
        exception_formatter = dev.RichTracebackFormatter(show_locals=False)
    colors = not os.environ.get("NO_COLOR") and (bool(os.environ.get("FORCE_COLOR")) or sys.stderr.isatty())
    return [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        dev.set_exc_info,
        structlog.processors.TimeStamper(fmt="%Y-%m-%d %H:%M:%S", utc=False),
        dev.ConsoleRenderer(colors=colors, exception_formatter=exception_formatter),
    ]


# One chain for every logger, built when the first logger needs it.
_unconfigured_processors = cache(console_processors)


# Set by `print_every_event_until_configured()`, for AGENTS_SDK_DEBUG=1.
_print_every_event = False


def print_every_event_until_configured() -> None:
    """Make the SDK's loggers print every event while the process has not configured structlog.

    They then use structlog's default output: every level, on stdout. AGENTS_SDK_DEBUG=1 calls this once.
    It changes only these loggers, not the root logger or structlog's configuration, and a later
    ``structlog.configure()`` still applies.
    """
    global _print_every_event
    _print_every_event = True


class _ReplaySafeLogger:
    """A structlog logger that follows the host's logging configuration and drops its events while
    Workflow code replays.

    Once the process has configured structlog, events follow that configuration. Until then, they go
    through the stdlib logger of the same name, and never reach structlog's default output, which
    prints every level to stdout, unless AGENTS_SDK_DEBUG=1 asked for that with
    ``print_every_event_until_configured()``. This logger applies, to itself only, the configuration
    that importing the SDK once set for the whole process: the console chain without frame locals and
    a floor at INFO. The host owns the process-wide logging configuration, so this logger only reads it.

    The replay check runs when a log method is called, also for a method kept from an earlier lookup.
    ``bind``, ``new``, ``unbind`` and ``try_unbind`` return a ``_ReplaySafeLogger`` with the new bound
    values, so a derived logger keeps both rules. Every other attribute is the target logger's. Keep in
    sync with ``_ReplaySafeLogger`` in the Harness's ``runtime/logging.py``.
    """

    def __init__(self, name: str, context: dict[str, Any] | None = None) -> None:
        self._name = name
        self._context = context or {}
        # Lazy proxies: each reads structlog's configuration when it logs, so a later `structlog.configure()`
        # still applies. Building them once spares a module logger that work on every call.
        self._structlog = structlog.get_logger(name)
        self._unconfigured = structlog.wrap_logger(
            logging.getLogger(name),
            processors=_unconfigured_processors(),
            wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
            context_class=dict,
        )

    def _target(self) -> Any:
        # Without a configuration, the structlog proxy prints every event to stdout.
        target = self._structlog if structlog.is_configured() or _print_every_event else self._unconfigured
        return target.bind(**self._context) if self._context else target

    def bind(self, **new_values: Any) -> "_ReplaySafeLogger":
        return _ReplaySafeLogger(self._name, {**self._context, **new_values})

    def new(self, **new_values: Any) -> "_ReplaySafeLogger":
        return _ReplaySafeLogger(self._name, dict(new_values))

    def unbind(self, *keys: str) -> "_ReplaySafeLogger":
        context = dict(self._context)
        for key in keys:
            # A missing key raises KeyError, as structlog's `unbind` does.
            del context[key]
        return _ReplaySafeLogger(self._name, context)

    def try_unbind(self, *keys: str) -> "_ReplaySafeLogger":
        return _ReplaySafeLogger(self._name, {key: value for key, value in self._context.items() if key not in keys})

    def __getattr__(self, attribute: str) -> Any:
        if attribute.startswith("_"):
            # Private lookups (copy, pickle, half-built instances) must not reach the target.
            raise AttributeError(attribute)
        if attribute in _SYNC_LOG_METHODS or attribute in _ASYNC_LOG_METHODS:
            return _replay_checked_method(self._target, attribute)
        return getattr(self._target(), attribute)


def get_logger(name: str) -> Any:
    """Return a structlog logger for ``name`` that drops its events while Workflow code replays."""
    return _ReplaySafeLogger(name)


__all__ = ["get_contextvars", "get_logger", "workflow_code_replays"]
