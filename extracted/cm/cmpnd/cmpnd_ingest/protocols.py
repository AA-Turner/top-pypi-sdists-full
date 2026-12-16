"""What the transport requires of a producer, and what a producer requires of a sink.

The transport ships records; it does not build them. A trace's records are concrete
types (``trace_records``), so the trace contract is in the types: a producer builds a
``TraceStart``, ``ClosedSpan`` or ``CompletedTrace`` and hands it to a ``TraceSink``.

The eval and optimization runs, and the exporter's settings, are still producer objects
the transport reads. Their requirement is written as ``Protocol``s: the exact members
the transport reads, and nothing else. ``cmpnd.configuration.Config``,
``cmpnd.models.EvalRunBuilder`` and ``cmpnd.optimizers.tracker.OptimizationTracker``
satisfy them by shape. ``cmpnd`` builds on ``cmpnd_ingest``, and the transport imports
nothing from ``cmpnd``.

Every member is declared read-only (``@property``), deliberately: the transport never
assigns to one, and a read-only protocol member is covariant, so a caller whose field
is narrower than what is asked for here still satisfies it.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from .trace_records import ClosedSpan, CompletedTrace, TraceStart


@runtime_checkable
class ExporterConfig(Protocol):
    """The settings `BatchExporter` reads. `cmpnd.configuration.Config` is one."""

    @property
    def api_key(self) -> str: ...
    @property
    def endpoint(self) -> str:
        """The platform's address. The exporter sends to the ingest address the platform states."""
        ...

    @property
    def batch_size(self) -> int: ...
    @property
    def flush_interval_seconds(self) -> float: ...
    @property
    def max_queue_size(self) -> int: ...
    @property
    def max_export_workers(self) -> int: ...


class EvalRunRecord(Protocol):
    """An eval run: created running, patched with results when it ends."""

    def to_start_dict(self) -> dict[str, Any]: ...
    def to_api_dict(self) -> dict[str, Any]: ...


class OptimizationRunRecord(Protocol):
    """An optimization run.

    `mark_progress_delivered` is the one member that is not a
    serialization: what a progress body carried is pruned only after its PATCH
    succeeds, so the sender has to be able to acknowledge delivery back to
    whoever owns the run's state.

    A progress body carries every iteration point, proposal and candidate not yet
    acknowledged, so a newer
    body covers an older one. The sender relies on that: a progress update still
    waiting behind a slow one to the same run gives way to a newer one and is never
    sent. The sender calls `to_progress_dict` when an update's turn comes, after the
    run's previous update has finished, so the body never repeats what that update
    delivered.
    """

    @property
    def optimizer_type(self) -> str | None: ...
    @property
    def optimization_run_id(self) -> str | None: ...
    def to_api_dict(self) -> dict[str, Any]: ...
    def to_progress_dict(self) -> dict[str, Any]: ...
    def mark_progress_delivered(self, progress: dict[str, Any]) -> None: ...


class TraceSink(Protocol):
    """Where a producer reports its traces, spans and runs.

    ``cmpnd_ingest.exporter_http.BatchExporter`` sends them to serve. A worker's kernel
    installs a sink of its own that hands them to the worker. Each trace method takes
    the record of one trace route, so a trace cannot reach a sink without its started
    fact, nor end without its completion.
    """

    def export_trace_start(self, trace: TraceStart) -> None:
        """A trace started. Its spans and its end follow."""
        ...

    def export_span(self, span: ClosedSpan) -> None:
        """A span of a started trace closed."""
        ...

    def export_trace_finalize(self, trace: CompletedTrace) -> None:
        """A trace whose spans the sink already received ended."""
        ...

    def export_trace(self, trace: CompletedTrace) -> None:
        """A trace ended, and its spans travel with it."""
        ...

    def export_eval_start(self, eval_run: EvalRunRecord) -> str | None:
        """An eval run started. Returns the id its records carry, when the sink assigns one."""
        ...

    def export_eval_run(self, eval_run: EvalRunRecord) -> None:
        """An eval run ended."""
        ...

    def export_optimization_start(self, optimization_run: OptimizationRunRecord) -> str | None:
        """An optimization run started. Returns the id the sink assigned it, if any."""
        ...

    def export_optimization_progress(self, optimization_run: OptimizationRunRecord) -> None:
        """An optimization run made progress."""
        ...

    def export_optimization_complete(self, optimization_run: OptimizationRunRecord) -> None:
        """An optimization run ended."""
        ...

    def start(self) -> None:
        """Begin sending."""
        ...

    def flush(self, timeout: float = 5.0) -> bool:
        """Send what is queued. Returns whether the receiver accepted all of it in time."""
        ...

    def shutdown(self, timeout: float = 5.0) -> None:
        """Send what is queued and stop."""
        ...
