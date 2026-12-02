"""Exporter pool for client-scoped tracing, keyed by credentials.

A ``Client`` owns config and a callback, never an OS resource. Exporters live
here at module scope, keyed by ``(endpoint, api_key)`` and started on first use.
Each is one lane of the process's single sender thread
(:mod:`cmpnd_ingest.sender`), which flushes every lane at process exit. A client
that falls out of scope or is deleted releases nothing; its queued traces still
drain through that exit flush.

The pool honors a process-injected exporter. A worker replaces
``cmpnd.exporter._exporter`` with an in-memory collector to read traces back
with no server, and a test injects a recorder the same way; when the process has
set one, every client publishes through it rather than opening its own. Only when
no exporter is injected does a client get a pooled transport of its own.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from cmpnd_ingest import process_local
from cmpnd_ingest.protocols import TraceSink

from . import configuration, exporter

if TYPE_CHECKING:
    from . import exporter_http

_pool: dict[tuple[str, str], exporter_http.BatchExporter] = {}
# Per process, so a forked child never waits on a lock its parent held at the fork.
_pool_lock = process_local.Lock()


def _key(config: configuration.Config) -> tuple[str, str]:
    return (config.endpoint, config.api_key)


def _pooled(config: configuration.Config) -> exporter_http.BatchExporter:
    """Return the exporter for these credentials, starting it once."""
    with _pool_lock:
        key = _key(config)
        exp = _pool.get(key)
        if exp is None:
            from . import exporter_http

            exp = exporter_http.BatchExporter(config)
            exp.start()
            _pool[key] = exp
        return exp


def get_exporter(config: configuration.Config) -> TraceSink | None:
    """The exporter a client with this config publishes through.

    A genuine process injection wins; otherwise the pooled transport for these
    credentials. Returns ``None`` only when nothing is injected and the pooled
    transport has not been created — a caller that only reads never forces one.
    """
    injected = _worker_injection()
    if injected is not None:
        return injected
    with _pool_lock:
        return _pool.get(_key(config))


def ensure_exporter_started(config: configuration.Config) -> TraceSink:
    """Return this config's exporter, creating the pooled transport if needed."""
    injected = _worker_injection()
    if injected is not None:
        return injected
    return _pooled(config)


def _worker_injection() -> TraceSink | None:
    """A worker's directly-injected collector, or None.

    A worker replaces ``cmpnd.exporter._exporter`` with an in-memory collector and
    never calls ``cmpnd.configure()`` — it is the single tenant, so every trace
    belongs in that collector. ``auto_instrument`` also sets a process exporter,
    but through ``configure()``, and that one must NOT capture a client's traces:
    a client points at its own endpoint with its own key. So an injected exporter
    counts as a worker's only when no cmpnd config is set; once ``configure()``
    has run, a client publishes through its own credential-keyed pool instead.
    """
    injected = exporter.get_exporter()
    if injected is not None and configuration.get_config() is None:
        return injected
    return None


def flush(config: configuration.Config, timeout: float = 5.0) -> bool:
    """Drain this config's exporter so a just-written trace is visible.

    Returns ``True`` when the server accepted every queued record, ``False`` when
    one timed out, was refused or was dropped, or there is nothing to drain.
    """
    exp = get_exporter(config)
    if exp is not None:
        return exp.flush(timeout)
    return False


def _reset_for_tests() -> None:  # pyright: ignore[reportUnusedFunction]  # called from tests/, outside pyright's include
    """Drop pooled exporters. Test-only; the pool is otherwise process-lived."""
    with _pool_lock:
        _pool.clear()
