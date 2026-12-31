"""Trace and span context management using contextvars."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar, Token
from types import MappingProxyType, TracebackType
from typing import TYPE_CHECKING, Any, Literal, NamedTuple
from uuid import UUID, uuid4

from cmpnd_ingest.span_context import ExportContext, SpanContext
from cmpnd_ingest.trace_records import SpanContent

from . import configuration

if TYPE_CHECKING:
    from . import models
    from .trace_lifecycle import OpenSpan, StartedTrace

# The trace open in this context.
_current_trace: ContextVar[StartedTrace | None] = ContextVar("cmpnd_current_trace", default=None)
_producer_context: ContextVar[str | None] = ContextVar("cmpnd_producer_context", default=None)


def producer_context(encoded: str | None) -> _ProducerContext:
    """Bind one immutable producer snapshot without changing process configuration."""
    return _ProducerContext(encoded)


class _ProducerContext:
    # Generator context managers assign exception.__traceback__ while unwinding.
    # A worker's frozen WIT error must cross this boundary unchanged.
    def __init__(self, encoded: str | None) -> None:
        self._encoded = encoded
        self._token: Token[str | None] | None = None

    def __enter__(self) -> None:
        if self._token is not None:
            raise RuntimeError("producer context is already active")
        if self._encoded is not None and not isinstance(json.loads(self._encoded), dict):
            raise TypeError("producer context must be a JSON object")
        self._token = _producer_context.set(self._encoded)

    def __exit__(
        self, _kind: type[BaseException] | None, _error: BaseException | None, _traceback: TracebackType | None
    ) -> Literal[False]:
        if self._token is not None:
            _producer_context.reset(self._token)
            self._token = None
        return False


def _current_producer_context() -> dict[str, Any]:
    """Return a fresh view so a span cannot mutate another span's context."""
    encoded = _producer_context.get()
    return json.loads(encoded) if encoded else {}


# Stack of active spans (for nested spans). A tuple, replaced on every push and
# pop and never mutated: a context copy (``contextvars.copy_context()``, an
# asyncio task) shares the objects its parent context holds, so a mutable stack
# would let concurrent runs in sibling copies read each other's spans as their
# parent while each keeps its own trace.
_span_stack: ContextVar[tuple[OpenSpan, ...]] = ContextVar("cmpnd_span_stack", default=())

# Current eval run context
_current_eval_run: ContextVar[models.EvalRunBuilder | None] = ContextVar("cmpnd_current_eval_run", default=None)

# Current optimization run context (set during optimization, used to link
# evals). Prefixed text id (`op_…`), minted via cmpnd.identity.
_current_optimization_run_id: ContextVar[str | None] = ContextVar("cmpnd_current_optimization_run_id", default=None)

# The optimization phase the code running now serves. A local GEPA run sets it to
# "metric" around each metric call, so a trace the metric's grading module roots is
# labeled as the metric's, as a hosted run's kernel labels it through its callback's
# own phase. The kernel sets it to "rollout" around the program a rollout runs.
_current_optimization_phase: ContextVar[str | None] = ContextVar("cmpnd_current_optimization_phase", default=None)


def get_current_trace() -> StartedTrace | None:
    """The trace open in this context, or None."""
    return _current_trace.get()


def set_current_trace(trace: StartedTrace | None) -> None:
    """Open ``trace`` in this context, or clear it with None."""
    _current_trace.set(trace)


def get_current_span() -> OpenSpan | None:
    """The innermost span open in this context, or None."""
    stack = _span_stack.get()
    return stack[-1] if stack else None


SpanStartListener = Callable[[SpanContent], None]

# Called with each span's content as it is pushed, before it ends. A hosted kernel sets
# it to send each span's start to its worker, so the worker can end a span a run never
# ended when the run dies with the kernel (a deadline, a sandbox exit, a trap).
_span_start_listener: SpanStartListener | None = None


def set_span_start_listener(listener: SpanStartListener | None) -> SpanStartListener | None:
    """Install the span-start listener, or clear it with None. Returns the one it replaced."""
    global _span_start_listener
    previous = _span_start_listener
    _span_start_listener = listener
    return previous


def push_span(span: OpenSpan) -> None:
    """Push a span onto this context's stack, and tell the span-start listener."""
    _span_stack.set((*_span_stack.get(), span))
    listener = _span_start_listener
    if listener is not None:
        try:
            listener(span.content())
        except Exception:  # noqa: BLE001 — telemetry never fails the program
            pass


def pop_span() -> OpenSpan | None:
    """Pop the innermost span from this context's stack."""
    stack = _span_stack.get()
    if not stack:
        return None
    _span_stack.set(stack[:-1])
    return stack[-1]


def get_current_eval_run() -> models.EvalRunBuilder | None:
    """Get the current eval run."""

    return _current_eval_run.get()


def set_current_eval_run(eval_run: models.EvalRunBuilder | None) -> None:
    """Set the current eval run."""
    _current_eval_run.set(eval_run)


def get_current_optimization_run_id() -> str | None:
    """Get the current optimization run ID (if running inside an optimization)."""
    return _current_optimization_run_id.get()


def set_current_optimization_run_id(optimization_run_id: str | None) -> None:
    """Set the current optimization run ID."""
    _current_optimization_run_id.set(optimization_run_id)


def get_current_optimization_phase() -> str | None:
    """The optimization phase the running code serves, or None outside one."""
    return _current_optimization_phase.get()


@contextmanager
def optimization_phase(phase: str) -> Generator[None]:
    """Run the block as the optimization phase ``phase``, restoring the outer phase after."""
    from . import labels

    if phase not in labels.OPTIMIZATION_PHASES:
        raise ValueError(f"optimization phase must be one of {list(labels.OPTIMIZATION_PHASES)}, got {phase!r}")
    token = _current_optimization_phase.set(phase)
    try:
        yield
    finally:
        _current_optimization_phase.reset(token)


# Labels the SDK's own runtime puts on every trace that starts in this context, such
# as the predictor a worker kernel's per-component judge scores. Reserved keys are
# allowed, because only SDK and kernel code sets these.
_current_trace_labels: ContextVar[tuple[tuple[str, str], ...]] = ContextVar("cmpnd_current_trace_labels", default=())


def get_current_trace_labels() -> dict[str, str]:
    """The labels a trace starting now takes from its context."""
    return dict(_current_trace_labels.get())


@contextmanager
def trace_labels(labels: dict[str, str]) -> Generator[None]:
    """Label every trace that starts in the block, over the outer block's labels.

    For the SDK's and the kernel's own keys. User code names labels through
    ``cmpnd.configure(labels=...)``, which refuses a reserved key.
    """
    token = _current_trace_labels.set(tuple({**dict(_current_trace_labels.get()), **labels}.items()))
    try:
        yield
    finally:
        _current_trace_labels.reset(token)


# The program each optimization run this process started optimizes, by run id. A trace
# linked to a run that names no program of its own takes its run's, so everything a run
# emits is reachable through that program: GEPA's reflection and judge calls, a judge
# module's trace, the rollouts. Keyed by run id rather than held in a context variable
# because the run id reaches a trace two ways (the callback's field and a context
# variable, for evaluator threads), and whichever way a trace learns its run, this
# answers for it. One entry per run, kept for the life of the process: a trace may still
# be built after its run's record settles, and the map holds two short strings a run.
_optimization_program_ids: dict[str, str] = {}


def set_optimization_program_id(optimization_run_id: str, program_id: str) -> None:
    """Record the program an optimization run optimizes, once the run has both ids."""
    _optimization_program_ids[optimization_run_id] = program_id


def optimization_program_id(optimization_run_id: str | None) -> str | None:
    """The program the optimization run ``optimization_run_id`` optimizes, or None.

    None for no run, and for a run that names no program, as one whose generated name
    serve could not answer for does.
    """
    if optimization_run_id is None:
        return None
    return _optimization_program_ids.get(optimization_run_id)


class TraceDescription(NamedTuple):
    """What an optimizer's tracked compile says about a trace that is starting in its run."""

    # One of `cmpnd.labels.OPTIMIZATION_PHASES`, or None for the phase the SDK works out.
    phase: str | None = None
    labels: Mapping[str, str] = MappingProxyType({})
    # The program the trace goes to, or None for the program the run optimizes. An
    # optimizer whose own models do much work names them, so the program's traces stay its own.
    program_name: str | None = None


TraceDescriber = Callable[[str], TraceDescription | None]

# The describer of each optimization run that has one, by run id, for the reason
# `_optimization_program_ids` is keyed by run id.
_trace_describers: dict[str, TraceDescriber] = {}


def set_trace_describer(optimization_run_id: str, describer: TraceDescriber | None) -> None:
    """Call ``describer`` with the id of each trace that starts in a run, or clear it with None.

    The call runs in the thread and the context that start the trace, before anything about
    the trace is sent. A tracked compile learns the trace's id while the trace is still open,
    and answers with the trace's phase, labels and program. It must return quickly.
    """
    if describer is None:
        _trace_describers.pop(optimization_run_id, None)
    else:
        _trace_describers[optimization_run_id] = describer


def describe_trace(optimization_run_id: str | None, trace_id: str) -> TraceDescription:
    """What the run's describer says about a trace that is starting. Empty without one, and when it fails."""
    from . import labels

    describer = _trace_describers.get(optimization_run_id) if optimization_run_id is not None else None
    if describer is None:
        return TraceDescription()
    try:
        described = describer(trace_id) or TraceDescription()
        if described.phase is not None and described.phase not in labels.OPTIMIZATION_PHASES:
            raise ValueError(f"phase must be one of {list(labels.OPTIMIZATION_PHASES)}, got {described.phase!r}")
        return described
    except Exception:  # noqa: BLE001 — telemetry never fails the program
        logging.getLogger("cmpnd").warning("cmpnd: a trace's description failed", exc_info=True)
        return TraceDescription()


# The kinds of call `warn_untraced_once` has warned about, so each warns once per process.
_untraced_warned: set[str] = set()


def warn_untraced_once(kind: str) -> None:
    """Warn, once per process for each ``kind``, that a call ran with no trace in its context.

    Such a call records no span: a span outside any trace would reach serve as a
    one-span trace that never starts. The usual cause is a thread that does not
    carry the caller's context, which loses the trace the caller has open.
    """
    if kind in _untraced_warned:
        return
    _untraced_warned.add(kind)
    logging.getLogger("cmpnd").warning(
        "cmpnd: a %s ran with no trace in its context, so cmpnd does not trace it. "
        "A thread that does not carry the caller's context loses the trace the caller has open: "
        "start the thread's work with contextvars.copy_context().run(...) to keep the call in its "
        "program's trace. This warning appears once per process.",
        kind,
    )


def _ambient_span_context() -> SpanContext:
    """The context of a span outside any trace in this context.

    The run the producer bound wins over the process configuration, as a run's
    settings are more specific.
    """
    config = configuration.get_config()
    producer = _current_producer_context()
    optimization_run_id = producer.get("optimization_run_id") or get_current_optimization_run_id()
    eval_run = get_current_eval_run()
    return SpanContext(
        program_id=producer.get("program_id")
        or (config.program_id if config else None)
        or optimization_program_id(optimization_run_id),
        deployment_id=producer.get("deployment_id"),
        deployment_run_id=producer.get("deployment_run_id"),
        optimization_run_id=optimization_run_id,
        eval_run_id=producer.get("eval_run_id") or (eval_run.eval_run_id if eval_run else None),
        compiled_from_run_id=producer.get("compiled_from_run_id"),
    )


def create_child_span(
    name: str,
    span_type: models.SpanType,
    *,
    root: bool = False,
    parent: OpenSpan | None = None,
    span_context: SpanContext | None = None,
    export_context: ExportContext | None = None,
    adapter_type: str | None = None,
    max_input_size: int | None = None,
    max_output_size: int | None = None,
) -> OpenSpan:
    """Open a span under the innermost span in this context, in the trace open in it.

    Args:
        name: Span name (e.g., "Predict.forward", "Tool.search")
        span_type: The type of span (MODULE, LM_CALL, etc.)
        root: The span roots its trace, taking no parent even when a span sits
            above it on the stack — for a span nested under one that does not
            parent it, such as DSPy's ``Evaluate``.
        parent: The span to open under, instead of the innermost one. The span
            joins its trace.
        span_context: The context the span carries, when it is not its trace's.
        export_context: The program decision the span shares, when it is not its
            trace's.

    Returns:
        A new ``OpenSpan``, not yet pushed to the context stack.
    """
    from .trace_lifecycle import OpenSpan

    trace = get_current_trace()
    explicit = parent is not None
    if not explicit and not root:
        parent = get_current_span()
    trace_id: UUID
    if explicit and parent is not None:
        trace_id = parent.trace_id
    else:
        trace_id = trace.trace_id if trace is not None else uuid4()
    in_trace = trace is not None and trace.trace_id == trace_id
    if span_context is None:
        if in_trace and trace is not None:
            span_context = trace.span_context()
        elif explicit and parent is not None:
            span_context = parent.context
        else:
            span_context = _ambient_span_context()
    if export_context is None:
        if in_trace and trace is not None:
            export_context = trace.export_context
        elif explicit and parent is not None:
            export_context = parent.export_context
        else:
            export_context = ExportContext(program_id=span_context.program_id, resolved=True)
    return OpenSpan(
        span_id=uuid4(),
        trace_id=trace_id,
        name=name,
        context=span_context,
        export_context=export_context,
        span_type=span_type,
        parent_span_id=parent.span_id if parent is not None else None,
        adapter_type=adapter_type,
        max_input_size=max_input_size,
        max_output_size=max_output_size,
    )


def clear_context() -> None:
    """Clear all trace/span context. Useful for testing."""
    _current_trace.set(None)
    _producer_context.set(None)
    _span_stack.set(())
    _current_eval_run.set(None)
    _current_optimization_run_id.set(None)
    _current_optimization_phase.set(None)
    _current_trace_labels.set(())
    _optimization_program_ids.clear()
    _trace_describers.clear()
    _untraced_warned.clear()
