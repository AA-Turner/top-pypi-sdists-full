"""Eval handling extracted from CmpndCallback.

Manages EvalRunBuilder lifecycle: creation in on_evaluate_start,
per-example result processing and export in on_evaluate_end.
"""

from __future__ import annotations

import functools
import logging
import types
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any
from uuid import UUID

from cmpnd_ingest import process_local
from cmpnd_ingest.trace_records import CompletedTrace

from . import context, helpers, identity, models, program_naming

if TYPE_CHECKING:
    from .trace_lifecycle import OpenSpan

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class _EvalTraceSummary:
    """What an evaluation needs from a trace after the callback exports it."""

    trace_id: UUID
    start_time: datetime | None
    duration_ns: int
    total_tokens: int
    total_cost: float
    adapter_type: str | None


class EvalHandler:
    """Handles DSPy evaluation start/end lifecycle.

    Extracted from CmpndCallback to reduce callback.py size.
    Owns eval-specific state; shares references to callback state
    that crosses concern boundaries.
    """

    def __init__(self, callback: Any) -> None:
        # Reference to parent callback for shared state
        self._callback = callback

        # Eval-specific state
        self._eval_call_id_to_run: dict[str, models.EvalRunBuilder] = {}
        self._eval_traces: dict[str, list[_EvalTraceSummary]] = {}
        # Per Evaluate call: the exception a metric raised, and the prediction it
        # was grading, keyed by the identity of the devset example it graded.
        # DSPy's executor swallows the exception, so this is the only record.
        self._metric_failures: dict[str, dict[int, tuple[Exception, Any]]] = {}
        # Per process, so a forked child never waits on a lock its parent held at the fork.
        self._metric_failures_lock = process_local.Lock()
        # Per Evaluate call: the Evaluate instance and the metric it held before
        # on_evaluate_start wrapped it, restored in on_evaluate_end.
        self._wrapped_metrics: dict[str, tuple[Any, Any]] = {}
        # The Evaluate instance per call, for its failure_score.
        self._evaluate_instances: dict[str, Any] = {}
        # Evaluate calls made outside any open trace. Their span is a stack
        # marker only: it parents no program run, and the eval run record holds
        # everything on it, so it is never exported.
        self._detached_eval_spans: set[str] = set()

    def collect_trace(self, trace: CompletedTrace) -> None:
        """Retain the result fields for a trace whose evaluation is still running."""
        run_id = trace.started.eval_run_id
        if run_id is None:
            return
        traces = self._eval_traces.get(run_id)
        if traces is not None:
            traces.append(
                _EvalTraceSummary(
                    trace_id=trace.trace_id,
                    start_time=trace.start_time,
                    duration_ns=trace.completion.duration_ns,
                    total_tokens=trace.total_tokens,
                    total_cost=trace.total_cost,
                    adapter_type=trace.adapter_type,
                )
            )

    @property
    def active_eval_run(self) -> models.EvalRunBuilder | None:
        return self._callback._active_eval_run

    @active_eval_run.setter
    def active_eval_run(self, value: models.EvalRunBuilder | None) -> None:
        self._callback._active_eval_run = value

    def on_evaluate_start(
        self,
        call_id: str,
        instance: Any,
        inputs: dict[str, Any],
    ) -> None:
        """Handle evaluation start - creates EvalRunBuilder for tracking."""
        from . import callback

        dspy, _ = callback._get_dspy()

        # Create the eval run. No id minted here — the server assigns
        # it via the synchronous export_eval_start below, once the header
        # fields (program/metric/dataset) are populated.
        eval_run = models.EvalRunBuilder(
            start_time=datetime.now(timezone.utc),
        )

        # Link to optimization run if we're inside one
        optimization_run_id = context.get_current_optimization_run_id()
        if optimization_run_id:
            eval_run.optimization_run_id = optimization_run_id
            logger.debug(f"Linking eval run to optimization run: {optimization_run_id}")

        # Debug: log what inputs we receive
        logger.debug(f"on_evaluate_start inputs keys: {inputs.keys()}")
        logger.debug(f"on_evaluate_start instance type: {type(instance)}")
        attrs = [a for a in dir(instance) if not a.startswith("_")]
        logger.debug(f"on_evaluate_start instance attrs: {attrs}")

        # Extract program info - DSPy may pass as positional arg or keyword
        program = inputs.get("program")
        # Check in args if not found directly
        if not program:
            args = inputs.get("args", ())
            if args and len(args) > 0:
                program = args[0]
        # Check in kwargs if not found
        if not program:
            kwargs = inputs.get("kwargs", {})
            program = kwargs.get("program")

        logger.debug(f"Extracted program: {program}, type: {type(program) if program else None}")

        if program:
            eval_run.module_class = program.__class__.__name__

            # The summary comes from the root signature, for human display.
            signature = identity.get_program_signature(program)
            if signature:
                eval_run.signature_summary = identity.build_signature_summary(signature)

            # Try to get model info from the program's LM
            lm = getattr(dspy.settings, "lm", None)
            if lm:
                eval_run.model_name = getattr(lm, "model", None)
                eval_run.model_provider = helpers.infer_provider(lm)

        # Extract metric name - check multiple locations
        metric = inputs.get("metric")
        if not metric:
            kwargs = inputs.get("kwargs", {})
            metric = kwargs.get("metric")
        # Also check instance for metric
        if not metric:
            metric = getattr(instance, "metric", None)

        logger.debug(f"Extracted metric: {metric}, type: {type(metric) if metric else None}")

        if metric:
            if callable(metric):
                eval_run.metric_name = helpers.get_metric_name(metric)
            else:
                eval_run.metric_name = str(metric)

        self._evaluate_instances[call_id] = instance
        self._wrap_instance_metric(call_id, instance, inputs)

        # Extract devset info - check multiple locations
        devset = inputs.get("devset")
        devset_len = len(devset) if devset else 0
        logger.debug(f"devset from inputs.get('devset'): {type(devset)}, len={devset_len}")

        if not devset:
            kwargs = inputs.get("kwargs", {})
            devset = kwargs.get("devset")
            logger.debug(f"devset from kwargs: {type(devset) if devset else None}")

        # Check instance for devset (Evaluate stores it)
        if not devset:
            devset = getattr(instance, "devset", None)
            logger.debug(f"devset from instance.devset: {type(devset) if devset else None}")

        # Also try 'dev' attribute (some DSPy versions)
        if not devset:
            devset = getattr(instance, "dev", None)
            logger.debug(f"devset from instance.dev: {type(devset) if devset else None}")

        logger.debug(f"Final devset: len={len(devset) if devset else 0}")
        logger.debug(f"Devset extraction: {type(devset)}, len={len(devset) if devset else 0}")

        if devset:
            eval_run.dataset_size = len(devset)
            # Use the same hash algorithm as the optimization path

            eval_run.dataset_hash = identity.compute_valset_hash(devset)
            dh = eval_run.dataset_hash[:16] if eval_run.dataset_hash else "EMPTY"
            logger.debug(f"Dataset hash computed: {dh}")

            # Store devset reference for dataset payload building
            eval_run._devset = list(devset)  # shallow copy
            # Fire pre-flight check (synchronous, short timeout). It asks the
            # account the run publishes to: a client's own, else the global one.
            from . import dataset_sync

            try:
                eval_run._dataset_exists = dataset_sync.check_dataset_exists(
                    eval_run.dataset_hash, self._callback._own_config
                )
            except Exception:
                eval_run._dataset_exists = None  # Will include examples as fallback

        exp = self._callback._current_exporter()
        eval_run.program_id = self._program_id(exp, program, eval_run.optimization_run_id)

        logger.info(
            f"EvalRun created: program_id={eval_run.program_id}, "
            f"module_class={eval_run.module_class}, "
            f"metric_name={eval_run.metric_name}, "
            f"dataset_hash={eval_run.dataset_hash}, "
            f"dataset_size={eval_run.dataset_size}"
        )

        # The SDK doesn't mint the eval_run_id — the component behind
        # the exporter (serve/observe, or deploy in-Lambda) assigns it. Obtain
        # it synchronously now, before any eval trace ships, since every
        # in-flight trace and the dict keys / span below are stamped with it.
        if exp:
            eval_run.eval_run_id = exp.export_eval_start(eval_run)

        # Store mappings
        self._eval_call_id_to_run[call_id] = eval_run
        self._eval_traces[str(eval_run.eval_run_id)] = []

        # Set current eval run context (both contextvar and instance var for thread safety)
        context.set_current_eval_run(eval_run)
        self.active_eval_run = eval_run

        # Also create a span for the evaluation itself. Program runs beneath it
        # root their own traces, so outside an open trace the span belongs to no
        # trace. It stays on the stack, where on_module_start reads it, and is
        # never exported: on its own it would be a one-span trace that never
        # finishes.
        span = context.create_child_span("Evaluate", models.SpanType.EVALUATION)
        if context.get_current_trace() is None:
            self._detached_eval_spans.add(call_id)
            # A custom span the metric opens beneath it has no trace to join either.
            span.in_started_trace = False

        # Capture evaluation config in span attributes
        span.attributes["eval.run_id"] = str(eval_run.eval_run_id)
        span.attributes["eval.module_class"] = eval_run.module_class or ""
        span.attributes["eval.metric_name"] = eval_run.metric_name or ""
        span.attributes["eval.dataset_size"] = str(eval_run.dataset_size)

        self._callback._call_id_to_span[call_id] = span
        context.push_span(span)

    def _wrap_instance_metric(self, call_id: str, instance: Any, inputs: dict[str, Any]) -> None:
        """Record what the Evaluate instance's own metric raises, for the eval record.

        ``dspy.Evaluate`` runs each example on an executor that catches the
        metric's exception, logs it and puts ``(dspy.Prediction(), failure_score)``
        in the example's slot. The SDK sees only that placeholder. Wrapping the
        metric for the call keeps the exception and the prediction it graded.
        Only the instance's metric can be wrapped: a metric passed to the call
        reaches DSPy as an argument the callback cannot replace.
        """
        if inputs.get("metric") is not None:
            return
        metric = getattr(instance, "metric", None)
        if not callable(metric):
            return
        failures: dict[int, tuple[Exception, Any]] = {}
        lock = self._metric_failures_lock

        @functools.wraps(metric)
        def recording_metric(example: Any, prediction: Any, *args: Any, **kwargs: Any) -> Any:
            try:
                return metric(example, prediction, *args, **kwargs)
            except Exception as exc:
                with lock:
                    failures[id(example)] = (exc, prediction)
                raise

        # DSPy names a metric's results column by __name__ for a function and by
        # class for any other callable, so a callable object keeps its class name.
        if not isinstance(metric, types.FunctionType):
            recording_metric.__name__ = type(metric).__name__
        try:
            instance.metric = recording_metric
        except AttributeError:
            return
        self._metric_failures[call_id] = failures
        self._wrapped_metrics[call_id] = (instance, metric)

    def _restore_instance_metric(self, call_id: str) -> None:
        wrapped = self._wrapped_metrics.pop(call_id, None)
        if wrapped is not None:
            instance, metric = wrapped
            instance.metric = metric

    def _program_id(self, exp: Any, program: Any, optimization_run_id: str | None) -> str | None:
        """The program id the eval run carries, resolved the way a trace's is.

        A program name the call declares wins over the callback's program id. A run
        that has neither takes the program of the optimization run it belongs to, else
        the name the SDK generates for the evaluated program, the name its traces carry.
        The exporter resolves either name now, on the caller's thread, because the run's
        start is sent synchronously and must carry the id. The exporter keeps the answer
        for the process, so a name its traces already resolved costs no request. A name
        the exporter cannot resolve leaves the run without an id.
        """
        from . import callback

        name = callback._declared_program_name()
        if name is None:
            program_id = self._callback._resolve_program_id() or context.optimization_program_id(optimization_run_id)
            if program_id is not None or program is None:
                return program_id
            return program_naming.resolve_generated_name(exp, program_naming.generated_program_name(program))
        # Read with getattr because the member is optional: an in-memory collector
        # that resolves no names has none.
        resolve = getattr(exp, "resolve_program_name", None)
        program_id = resolve(name) if callable(resolve) else None
        return program_id if isinstance(program_id, str) else None

    def _close_evaluate_span(
        self, span: OpenSpan | None, ended_at: datetime, exception: BaseException | None, detached: bool
    ) -> None:
        """Close the Evaluate span, and report it when it joined a streaming trace.

        A detached span, one opened outside any trace, is never reported: on its own it
        would be a one-span trace that never starts.
        """
        if span is None:
            return
        closed = span.close(at=ended_at, error=exception)
        if not detached and self._callback._should_stream_span(closed):
            exp = self._callback._current_exporter()
            if exp:
                exp.export_span(closed)

    def on_evaluate_end(
        self,
        call_id: str,
        outputs: Any | None,
        exception: Exception | None = None,
    ) -> None:
        """Handle evaluation completion - finalizes and exports EvalRunBuilder."""
        self._restore_instance_metric(call_id)
        metric_failures = self._metric_failures.pop(call_id, {})
        evaluate_instance = self._evaluate_instances.pop(call_id, None)
        detached = call_id in self._detached_eval_spans
        self._detached_eval_spans.discard(call_id)

        # Get the eval run
        eval_run = self._eval_call_id_to_run.pop(call_id, None)

        # The Evaluate span ends now, and closes once its score is recorded.
        span = self._callback._call_id_to_span.pop(call_id, None)
        ended_at = datetime.now(timezone.utc)
        if span:
            context.pop_span()

        if not eval_run:
            logger.warning(f"No eval run found for call_id: {call_id}")
            context.set_current_eval_run(None)
            self._close_evaluate_span(span, ended_at, exception, detached)
            return

        # Extract results from outputs
        collected = self._eval_traces.pop(str(eval_run.eval_run_id), [])
        eval_traces: list[_EvalTraceSummary] = []
        if exception:
            eval_run.set_error(exception)
        else:
            # DSPy returns EvaluationResult or (score, results) tuple
            overall_score = 0.0
            results = []

            # Try to extract from EvaluationResult
            if hasattr(outputs, "score"):
                overall_score = float(outputs.score)  # pyright: ignore[reportOptionalMemberAccess]
            elif isinstance(outputs, (int, float)):
                overall_score = float(outputs)
            elif isinstance(outputs, tuple) and len(outputs) >= 1:
                overall_score = float(outputs[0])

            # Try to extract per-example results
            if hasattr(outputs, "results"):
                results = outputs.results  # pyright: ignore[reportOptionalMemberAccess, reportAttributeAccessIssue]
            elif isinstance(outputs, tuple) and len(outputs) >= 2:
                results = outputs[1] if isinstance(outputs[1], list) else []

            # Every trace this eval run collected, in execution order. The order
            # matters only for _last_eval_trace_ids below — examples are matched
            # by identity, never by position (see traces_by_id).
            min_time = datetime.min.replace(tzinfo=timezone.utc)
            eval_traces = sorted(collected, key=lambda t: t.start_time or min_time)

            # A metric that asks a model to grade the answer makes its call
            # after the program's own trace has closed, so the grader opens a
            # trace of its own and this list holds roughly twice as many traces
            # as there are results. Handing result N the Nth trace therefore
            # gives an example whichever run happened to sort into its slot —
            # the grader's tokens, the grader's cost and a trace link pointing
            # at a grading call. The callback stamps each returned Prediction
            # with the trace id of the run that produced it, so that stamp —
            # not a position — is what a result is matched on.
            traces_by_id = {str(t.trace_id): t for t in eval_traces}
            # Imported here, not at module scope: callback imports eval_handler.
            from . import callback

            logger.debug(f"Collected {len(eval_traces)} traces for eval run")
            for i, t in enumerate(eval_traces[:3]):  # Show first 3
                logger.debug(f"  Trace {i}: tokens={t.total_tokens}, cost={t.total_cost}")

            # Process per-example results
            for idx, result_item in enumerate(results):
                example_builder = models.EvalExampleBuilder(
                    eval_run_id=eval_run.eval_run_id,
                    example_index=idx,
                )

                # Unpack result - DSPy returns (example, prediction, score)
                if isinstance(result_item, tuple) and len(result_item) >= 3:
                    example, prediction, score = result_item[:3]
                    # The metric raised on this example: DSPy put a placeholder
                    # in its slot, and the wrapper kept the real prediction.
                    metric_failure = metric_failures.get(id(example))
                    if metric_failure is not None:
                        prediction = metric_failure[1]

                    # The example's own split: what dspy.Evaluate called the program
                    # with, and what the metric scored against. A signature types one
                    # LM call, never the program, so it never splits an example.
                    inputs, expected_output = helpers.split_example(example)
                    example_builder.inputs = inputs
                    if expected_output:
                        example_builder.expected_output = expected_output

                    # Extract actual output from prediction
                    if hasattr(prediction, "toDict"):
                        example_builder.actual_output = prediction.toDict()
                    elif isinstance(prediction, dict):
                        example_builder.actual_output = prediction

                    # Set score - normalize to 0-100 scale. A failed example keeps
                    # the failure_score DSPy counted toward the run's score.
                    raw_score = float(score) if score is not None else 0.0
                    example_builder.score = raw_score * 100  # Convert to percentage
                    if metric_failure is not None:
                        example_builder.set_error(metric_failure[0])
                    elif _is_failure_placeholder(prediction, score, evaluate_instance):
                        example_builder.status = models.EvalExampleStatus.ERROR
                        example_builder.error_message = _UNRECORDED_FAILURE
                    else:
                        example_builder.passed = raw_score > 0
                        example_builder.status = models.EvalExampleStatus.COMPLETED

                    # Compute example hash for comparability
                    example_builder.example_hash = identity.compute_example_hash(example_builder.inputs)

                    # Match this result to the run that produced it, by the
                    # trace id the callback stamped on the prediction. No
                    # positional fallback: a result carrying no stamp is left
                    # unlinked, because a wrong trace, a wrong token count and a
                    # wrong cost are worse than none.
                    trace = traces_by_id.get(callback.trace_id(prediction) or "")
                    if trace is not None:
                        example_builder.trace_id = trace.trace_id
                        example_builder.duration_ns = trace.duration_ns

                        # Extract tokens and cost from trace
                        example_builder.total_tokens = trace.total_tokens
                        example_builder.cost = trace.total_cost
                    else:
                        logger.debug(f"Eval example {idx} carries no trace stamp; left unattributed")

                eval_run.add_example_result(example_builder)

            # Propagate adapter type from traces to eval run
            if eval_traces and not eval_run.adapter_type:
                for trace in eval_traces:
                    if trace.adapter_type:
                        eval_run.adapter_type = trace.adapter_type
                        break

            # A run whose every example errored measured nothing, so it failed. A run
            # with some errored examples completed, and its error_examples count says
            # how many.
            examples = eval_run.passed_examples + eval_run.failed_examples + eval_run.error_examples
            if examples and eval_run.error_examples == examples:
                eval_run.finalize(
                    overall_score, models.EvalRunStatus.FAILED, error_message=f"All {examples} examples errored."
                )
            else:
                eval_run.finalize(overall_score, models.EvalRunStatus.COMPLETED)

            # Update span with final score
            if span:
                span.attributes["eval.score"] = str(overall_score)

        self._close_evaluate_span(span, ended_at, exception, detached)

        # Export the eval run
        exp = self._callback._current_exporter()
        if exp:
            exp.export_eval_run(eval_run)

        # Store the last eval's trace IDs before cleanup so the optimization
        # tracker can populate eval_trace_ids on iterations
        trace_ids = [t.trace_id for t in eval_traces]
        self._callback._last_eval_trace_ids = trace_ids
        if trace_ids and self._callback._active_optimization_run_id is not None:
            self._callback._unclaimed_eval_trace_ids.append(trace_ids)

        # Clean up
        context.set_current_eval_run(None)
        self.active_eval_run = None


# What an example that failed without a recorded exception says. DSPy logs the
# exception and keeps nothing the callback can read.
_UNRECORDED_FAILURE = "The program or the metric raised on this example; dspy.Evaluate logged the exception"


def _is_failure_placeholder(prediction: Any, score: Any, evaluate_instance: Any) -> bool:
    """Whether ``dspy.Evaluate`` put its failure placeholder in an example's slot.

    When the program or the metric raises, Evaluate records
    ``(dspy.Prediction(), failure_score)``. An instrumented program's own
    prediction carries the trace stamp, so an empty, unstamped prediction scored
    at the failure score is the placeholder.
    """
    from . import callback

    if prediction is None or callback.trace_id(prediction) is not None:
        return False
    keys = getattr(prediction, "keys", None)
    if not callable(keys):
        return False
    held = keys()
    if not isinstance(held, Iterable) or any(True for _ in held):
        return False
    failure_score = getattr(evaluate_instance, "failure_score", 0.0)
    return score == failure_score
