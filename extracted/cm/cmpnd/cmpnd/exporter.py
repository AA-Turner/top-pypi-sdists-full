"""Which exporter the SDK is currently publishing through, and its lifecycle.

The HTTP implementation lives in :mod:`cmpnd.exporter_http`; this module holds
only the global that names the current one. The split is an import-weight
change: :mod:`cmpnd.callback` reaches this module for
:func:`ensure_exporter_started` and :func:`get_exporter` and nothing else, so
with the transport moved out the whole trace-production path — ``callback``,
``models``, ``context``, ``helpers``, ``configuration``, ``eval_handler`` —
imports no third-party module at all, and *defining* a trace no longer costs
httpx's import. The transport is imported on first export instead, by the
process that actually exports.

The global is a ``TraceSink`` (``cmpnd_ingest.protocols``). The worker kernel
replaces it with a sink of its own that hands every record to the worker with no
server in the loop (``worker-wasm/guest/app/kernel_app.py``). It assigns
``cmpnd.exporter._exporter`` under ``_exporter_lock`` directly, which is why the
registry stays in this module while the implementation moves: an implementation
detail can be relocated, a seam other components already write to cannot.
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, Any

from cmpnd_ingest import process_local
from cmpnd_ingest.protocols import TraceSink

from . import configuration

if TYPE_CHECKING:
    from cmpnd_ingest.sender import SenderHealth

    # Redundant aliases, which is PEP 484's way of saying "re-exported" rather than
    # "imported for local use". Without them a type checker is right to warn that
    # `from cmpnd.exporter import BatchExporter` reaches a private import — and these
    # two names are deliberately still part of this module's surface, so saying so
    # here is the fix rather than silencing the warning at each callsite. The runtime
    # half is `__getattr__` at the bottom of this file.
    from .exporter_http import BatchExporter as BatchExporter
    from .exporter_http import ExportItem as ExportItem

_exporter: TraceSink | None = None
# Per process, so a forked child never waits on the lock a thread of its parent held
# at the fork, such as one shutting the exporter down.
_exporter_lock = process_local.Lock()


def get_exporter() -> TraceSink | None:
    """The process's sink: the HTTP exporter, a worker kernel's own sink, or None."""
    return _exporter


def ensure_exporter_started() -> TraceSink | None:
    """Ensure the exporter is started, creating it if necessary."""
    global _exporter

    with _exporter_lock:
        if _exporter is None:
            config = configuration.get_config()
            if config:
                # The one place the transport is imported at run time. An
                # unconfigured SDK — and every collector-backed host, which
                # installs its own exporter before the callback asks for one —
                # never reaches it.
                from .exporter_http import BatchExporter

                _exporter = BatchExporter(config)
                _exporter.start()
        return _exporter


def flush_exporter(timeout: float = 5.0) -> bool:
    """Force-publish everything the global exporter has queued, keeping it running.

    A non-destructive alternative to :func:`shutdown_exporter` for a mid-run
    reader that wants the just-produced trace to exist server-side before
    fetching it — without tearing the exporter down (which would silently stop
    later spans from publishing).

    Returns ``True`` only when the server accepted every queued record within
    ``timeout``, and ``False`` when one timed out, was refused or was dropped, or
    there is no exporter running — so a caller can avoid fetching a trace that may
    not have been published, rather than assuming success.
    """
    exp = get_exporter()
    if exp:
        return exp.flush(timeout)
    return False


def flush(timeout: float = 5.0) -> bool:
    """Send everything this process has queued, for every client and key, within ``timeout``.

    Call it before a serverless handler returns, because the platform may freeze
    the process as soon as it does. Returns ``True`` when the server accepted every
    queued record in time, and also when this process never recorded a trace. A
    record that timed out, was refused or was dropped makes it ``False``.
    """
    sender = sys.modules.get("cmpnd_ingest.sender")
    if sender is None:  # nothing in this process ever started sending
        return True
    return sender.flush(timeout)


def sender_health() -> SenderHealth:
    """Whether this process's sender thread runs, why it last failed to start, and what it sent and dropped."""
    from cmpnd_ingest import sender

    return sender.health()


def shutdown_exporter() -> None:
    """Shutdown the global exporter.

    The exporter leaves the registry under the lock and shuts down outside it, so a
    thread that records meanwhile never waits out the shutdown's final flush.
    """
    global _exporter

    with _exporter_lock:
        found, _exporter = _exporter, None
    if found:
        found.shutdown()


# The transport's two names, still importable from here (PEP 562). Moving the
# implementation was supposed to change what `import cmpnd.exporter` costs, not
# what it offers, and `from cmpnd.exporter import BatchExporter` is what callers
# already write. Resolving on attribute access is what keeps the two facts
# compatible — the import happens only if someone asks for the name.
_MOVED_TO_TRANSPORT = ("BatchExporter", "ExportItem")


def __getattr__(name: str) -> Any:
    if name in _MOVED_TO_TRANSPORT:
        from . import exporter_http

        return getattr(exporter_http, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
