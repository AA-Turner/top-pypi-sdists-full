"""dspy.experimental.ReAnchor patch that records each compile as an optimization run.

ReAnchor fits the numeric settings of a program's decision outputs: the threshold
of a ``Noul``, the cuts of a ``Score`` and the weights of a ``Choice``. It changes
no instruction, so its run maps onto the optimization record this way:

- candidate 0 is the program as given, and candidate 1 is the calibrated program
- each output ReAnchor fitted is one iteration, whose parent and proposed texts are
  the output's settings before and after, as JSON, and whose decision evidence
  summarizes the calls ReAnchor fitted the output on (``_reanchor_evidence``)

ReAnchor reruns the whole trainset once for each candidate setting it tries, and
those reruns are nearly all cache hits. The calibration search therefore runs with
no CmpndCallback, so only the passes that score the program before and after
calibration send traces.

``patch_reanchor()`` is invoked lazily from ``cmpnd.auto_instrument()``. DSPy
releases before ReAnchor existed install nothing.
"""

from __future__ import annotations

import contextvars
import copy
import functools
import json
import threading
from collections.abc import Callable
from typing import Any, cast

from . import _gepa_patch, _reanchor_evidence, context

_reanchor_patched = False

# True while a tracked compile runs: ReAnchor's calibration search then runs with no
# CmpndCallback. A contextvar, so a compile in another thread is unaffected. The search
# itself runs in the compiling thread, which reads it.
_quiet_calibration_var: contextvars.ContextVar[bool] = contextvars.ContextVar("cmpnd_quiet_calibration", default=False)

# Marks the calibration wrapper _quiet_calibration installed on ReAnchor's module.
_QUIET_CALIBRATION_MARK = "_cmpnd_quiet_calibration"

# Marks a metric wrapper _judge_metric_calls installed, as `_gepa_patch` marks its own.
_JUDGED_METRIC_MARK = "_cmpnd_judges_metric_calls"

# The function ReAnchor's calibration calls once per output to record the evidence it fits
# on, as (program, predictor, field, ...) -> [evidence per call]. A DSPy without it
# records runs with no decision evidence.
_OBSERVE_HOOK = "_observe"

# Marks the evidence wrapper _capture_evidence installed on ReAnchor's calibrate module.
_CAPTURE_EVIDENCE_MARK = "_cmpnd_captures_evidence"

# The (predictor, field, evidence) entries a tracked compile's calibration recorded, or
# None outside one. The calibration calls the hook in the compiling thread.
_evidence_log_var: contextvars.ContextVar[list[tuple[Any, str, list[dict[str, Any]]]] | None] = contextvars.ContextVar(
    "cmpnd_reanchor_evidence", default=None
)

# Why a fitted output kept its original settings, when the fold check refused a better one.
_FOLD_CHECK_REFUSED = "A setting scored better on the training set and failed the fold check."


def reanchor_class() -> Any:
    """``dspy.experimental.ReAnchor``, or None when this DSPy has none."""
    try:
        import dspy.experimental  # pyright: ignore[reportMissingTypeStubs]  # dspy ships no stub for it
    except ImportError:
        return None
    return getattr(dspy.experimental, "ReAnchor", None)


def is_reanchor(optimizer: Any) -> bool:
    """Whether ``optimizer`` is a ReAnchor."""
    cls = reanchor_class()
    return cls is not None and isinstance(optimizer, cls)


def _quiet_calibration() -> Callable[[], None]:
    """Run the calibration search of a tracked compile with no CmpndCallback; return the undo.

    ``ReAnchor.compile`` calls ``calibrate`` by the name its module imported, so the
    wrapper replaces that name. It filters CmpndCallback out of ``dspy.settings`` for
    the search, and DSPy hands those settings to its evaluation threads. The wrapper is
    installed once and acts only while a tracked compile has set
    ``_quiet_calibration_var``. The undo resets that flag.
    """
    from dspy.teleprompt.reanchor import (  # pyright: ignore[reportMissingTypeStubs]  # dspy ships no stub for it
        reanchor,
    )

    calibrate = reanchor.calibrate
    if getattr(calibrate, _QUIET_CALIBRATION_MARK, False) is not True:

        @functools.wraps(calibrate)
        def quiet_calibrate(*args, **kwargs):
            if not _quiet_calibration_var.get():
                return calibrate(*args, **kwargs)
            import dspy

            from . import callback

            callbacks = dspy.settings.get("callbacks", []) or []
            kept = [cb for cb in callbacks if not isinstance(cb, callback.CmpndCallback)]
            with dspy.context(callbacks=kept):
                return calibrate(*args, **kwargs)

        setattr(quiet_calibrate, _QUIET_CALIBRATION_MARK, True)
        reanchor.calibrate = quiet_calibrate

    token = _quiet_calibration_var.set(True)
    return lambda: _quiet_calibration_var.reset(token)


def _restore_calibration() -> None:
    """Put ReAnchor's own ``calibrate`` back where the wrapper replaced it."""
    try:
        from dspy.teleprompt.reanchor import (  # pyright: ignore[reportMissingTypeStubs]  # dspy ships no stub for it
            reanchor,
        )
    except ImportError:
        return
    calibrate = reanchor.calibrate
    if getattr(calibrate, _QUIET_CALIBRATION_MARK, False) is True:
        reanchor.calibrate = getattr(calibrate, "__wrapped__")


def _capture_evidence() -> tuple[list[tuple[Any, str, list[dict[str, Any]]]], Callable[[], None]]:
    """Record the evidence ReAnchor's calibration fits each output on; return the log and the undo.

    The wrapper is installed once on ReAnchor's calibrate module and records only while
    a tracked compile has set ``_evidence_log_var``. Without the hook the log stays empty.
    """
    log: list[tuple[Any, str, list[dict[str, Any]]]] = []
    try:
        from dspy.teleprompt.reanchor import (  # pyright: ignore[reportMissingTypeStubs]  # dspy ships no stub for it
            calibrate,
        )
    except ImportError:
        return log, lambda: None
    observe = getattr(calibrate, _OBSERVE_HOOK, None)
    if not callable(observe):
        return log, lambda: None
    if getattr(observe, _CAPTURE_EVIDENCE_MARK, False) is not True:
        original = observe

        @functools.wraps(original)
        def observing(*args, **kwargs):
            evidence = original(*args, **kwargs)
            recording = _evidence_log_var.get()
            if recording is not None and len(args) >= 3 and isinstance(evidence, list):
                recording.append((args[1], str(args[2]), cast("list[dict[str, Any]]", evidence)))
            return evidence

        setattr(observing, _CAPTURE_EVIDENCE_MARK, True)
        setattr(calibrate, _OBSERVE_HOOK, observing)

    token = _evidence_log_var.set(log)
    return log, lambda: _evidence_log_var.reset(token)


def _restore_evidence_hook() -> None:
    """Put ReAnchor's own evidence hook back where the wrapper replaced it."""
    try:
        from dspy.teleprompt.reanchor import (  # pyright: ignore[reportMissingTypeStubs]  # dspy ships no stub for it
            calibrate,
        )
    except ImportError:
        return
    observe = getattr(calibrate, _OBSERVE_HOOK, None)
    if getattr(observe, _CAPTURE_EVIDENCE_MARK, False) is True:
        setattr(calibrate, _OBSERVE_HOOK, getattr(observe, "__wrapped__"))


def _decision_evidence(
    student: Any, result: Any, log: list[tuple[Any, str, list[dict[str, Any]]]]
) -> dict[str, dict[str, Any]]:
    """Each fitted output's evidence summary, keyed ``predictor.field``.

    ReAnchor calibrates a copy of the student and returns it, so the recorded predictors
    are the result's. The start setting is the student's, and the fitted one the result's.
    An output with no recorded evidence has no summary.
    """
    from dspy.teleprompt.reanchor import (  # pyright: ignore[reportMissingTypeStubs]  # dspy ships no stub for it
        calibrate,
    )

    starts = dict(calibrate.predictors(student))
    out: dict[str, dict[str, Any]] = {}
    for name, predict in calibrate.predictors(result):
        for field, kind in calibrate.decision_outputs(predict).items():
            recorded = [evidence for p, f, evidence in log if p is predict and f == field]
            named = _reanchor_evidence.kind_and_labels(kind)
            if not recorded or named is None or name not in starts:
                continue
            out[f"{name}.{field}"] = _reanchor_evidence.summarize(
                named[0],
                named[1],
                recorded[-1],
                calibrate.effective(starts[name], field),
                calibrate.effective(predict, field),
            )
    return out


class _MetricCalls:
    """A count of metric calls, shared by ReAnchor's evaluation threads."""

    def __init__(self) -> None:
        self.calls = 0
        self._lock = threading.Lock()

    def add(self) -> None:
        with self._lock:
            self.calls += 1


def _judge_metric_calls(optimizer: Any, counted: _MetricCalls) -> Callable[[], None]:
    """Run each of ``optimizer``'s metric calls as the metric phase and count it; return the undo.

    ReAnchor reads its metric from ``metric`` on every pass, so swapping in a wrapper
    for the compile reaches every call, including those of the calibration search.
    """
    metric = getattr(optimizer, "metric", None)
    if not callable(metric) or getattr(metric, _JUDGED_METRIC_MARK, False) is True:
        return lambda: None

    @functools.wraps(metric)
    def judged_metric(*args, **kwargs):
        counted.add()
        with context.optimization_phase("metric"):
            return metric(*args, **kwargs)

    setattr(judged_metric, _JUDGED_METRIC_MARK, True)
    optimizer.metric = judged_metric

    def restore() -> None:
        if getattr(optimizer, "metric", None) is judged_metric:
            optimizer.metric = metric

    return restore


def _decision_settings(program: Any) -> dict[str, dict[str, Any]]:
    """Each decision output's entry in its predictor's ``fields``, keyed ``predictor.field``.

    An output with no entry maps to ``{}``. The predictor names are those ReAnchor's
    report uses.
    """
    from dspy.teleprompt.reanchor import (  # pyright: ignore[reportMissingTypeStubs]  # dspy ships no stub for it
        calibrate,
    )

    settings: dict[str, dict[str, Any]] = {}
    for name, predict in calibrate.predictors(program):
        for field in calibrate.decision_outputs(predict):
            settings[f"{name}.{field}"] = copy.deepcopy(predict.fields.get(field) or {})
    return settings


def _instructions(program: Any) -> dict[str, str]:
    """Each predictor's instructions, keyed by its name, as a candidate carries them."""
    return {name: predictor.signature.instructions for name, predictor in program.named_predictors()}


def _setting_text(setting: dict[str, Any] | None) -> str:
    return json.dumps(setting or {}, sort_keys=True, default=str)


def _rejection_reason(row: dict[str, Any]) -> str:
    """Why ReAnchor kept an output's original settings."""
    check = row.get("fold_check") or {}
    if check.get("failed") and not check.get("passed"):
        return _FOLD_CHECK_REFUSED
    return str(row.get("skipped") or "The fitted settings did not beat the original.")


def _batch_sum(mean: float | None, batch_size: int) -> float | None:
    """A mean score as the sum over its batch, the form GEPA reports subsample scores in.

    Serve divides an iteration's subsample scores by its batch size, so the
    training scores ReAnchor reports as means travel as sums.
    """
    return None if mean is None else mean * batch_size


def _record_results(
    trk: Any,
    report: dict[str, Any],
    before: dict[str, dict[str, Any]],
    after: dict[str, dict[str, Any]],
    instructions: dict[str, str],
    trainset_size: int,
    evidence: dict[str, dict[str, Any]],
) -> None:
    """Fill ``trk``'s candidates, iterations and best score from ReAnchor's report."""
    from .optimizers import tracker

    if "val_score_before" in report:
        seed_score, fitted_score = report["val_score_before"], report["val_score"]
    else:
        seed_score, fitted_score = report["train_score_before"], report["train_score"]
    rows = list(report.get("fitted") or [])
    best = 1 if fitted_score > seed_score else 0

    trk.candidates = [
        tracker.CandidateData(
            candidate_idx=0,
            instructions=dict(instructions),
            val_aggregate_score=seed_score,
            is_pareto_member=best == 0,
        ),
        tracker.CandidateData(
            candidate_idx=1,
            instructions=dict(instructions),
            parent_indices=[0],
            discovery_iteration=len(rows),
            val_aggregate_score=fitted_score,
            is_pareto_member=best == 1,
        ),
    ]
    trk.best_candidate_idx = best
    trk.best_score = fitted_score if best == 1 else seed_score
    trk.pareto_frontier = [best]

    trk.iterations = []
    for number, row in enumerate(rows, start=1):
        key = f"{row['predictor']}.{row['field']}"
        kept = "value" in row
        iteration = tracker.IterationData(
            iteration=number,
            candidate_idx=0,
            components_updated=[key],
            eval_batch_size=trainset_size,
            parent_instructions={key: _setting_text(before.get(key))},
            proposed_instructions={key: _setting_text(after.get(key))},
            accepted=kept,
            rejection_reason=None if kept else _rejection_reason(row),
            subsample_score_before=_batch_sum(row.get("train_score_original"), trainset_size),
            subsample_score_after=_batch_sum(row.get("train_score"), trainset_size),
        )
        iteration.decision_evidence = evidence.get(key)
        iteration.finalize()
        # After finalize, which derives the mean from per-example scores ReAnchor
        # does not report.
        iteration.eval_mean_score = row.get("train_score_original") or 0.0
        trk.iterations.append(iteration)


def _run_tracked_compile(
    optimizer,
    student,
    *,
    trainset,
    valset,
    run_original,
    client_config=None,
    exporter_override=None,
):
    """Track one ReAnchor compile: mint a tracker, start, calibrate, finalize.

    Shared by the auto_instrument class patch (global account) and a client's
    optimize_program (the client's config and its own transport), as
    ``_gepa_patch._run_tracked_compile`` is for GEPA. ``run_original`` runs the
    actual compile and returns the calibrated program.
    """
    import dspy

    from . import callback, program_naming
    from .optimizers import tracker

    trk = tracker.OptimizationTracker(optimizer_type="reanchor", program_name="")
    if client_config is not None:
        trk.project_tags = client_config.project_tags
        trk.program_id = client_config.program_id
    trk._exporter_override = exporter_override

    lm = None
    try:
        lm = dspy.settings.lm
    except Exception:
        pass

    # Never `log_dir`: the tracker reads that key as a GEPA checkpoint to resume.
    config = {
        key: value
        for key, value in (
            ("num_threads", getattr(optimizer, "num_threads", None)),
            ("require_cache", getattr(optimizer, "require_cache", None)),
        )
        if value is not None
    }
    tracker.enrich_from_program(
        trk,
        student=student,
        trainset=trainset,
        valset=valset,
        lm=lm,
        config=config,
        metric_fn=getattr(optimizer, "metric", None),
    )

    if client_config is None and trk.program_id is None and callback._declared_program_name() is None:
        trk.generated_program_name = program_naming.generated_program_name(student)

    before = _decision_settings(student)
    instructions = _instructions(student)
    counted = _MetricCalls()

    restore_attribution = tracker.start_trace_attribution(trk)
    restore_metric = None
    restore_quiet = None
    restore_evidence = None

    try:
        restore_metric = _judge_metric_calls(optimizer, counted)
        restore_quiet = _quiet_calibration()
        evidence_log, restore_evidence = _capture_evidence()
        result = run_original()

        trk.total_metric_calls = trk.current_metric_calls = counted.calls
        trk.trainset_size = len(list(trainset))
        trk.valset_size = len(list(valset or []))
        try:
            evidence = _decision_evidence(student, result, evidence_log)
        except Exception:
            # The report falls back to the run's traces for an output with no summary.
            evidence = {}
        _record_results(
            trk, optimizer.report, before, _decision_settings(result), instructions, trk.trainset_size, evidence
        )
        trk.capture_compiled_program(result)
        trk.finalize()

        # Tag the calibrated program with the run id, after finalize, as the GEPA path
        # does, so a later optimization of it names this run as its origin.
        if hasattr(result, "__dict__"):
            result._optimization_run_id = str(trk.optimization_run_id)

        return result

    # BaseException for the reason `_gepa_patch._run_tracked_compile` gives: a run that
    # ends by any route stops claiming progress.
    except BaseException as e:
        trk.total_metric_calls = trk.current_metric_calls = counted.calls
        trk.finalize_error(e)
        raise

    finally:
        if restore_evidence is not None:
            restore_evidence()
        if restore_quiet is not None:
            restore_quiet()
        if restore_metric is not None:
            restore_metric()
        restore_attribution()


def patch_reanchor() -> None:
    """Patch ``ReAnchor.compile`` to record each compile. Idempotent."""
    global _reanchor_patched
    if _reanchor_patched:
        return
    cls = reanchor_class()
    if cls is None:
        return

    cls._cmpnd_original_compile = cls.compile

    def _patched_compile(self, student, *, trainset, valset=None, **kwargs):
        original = type(self)._cmpnd_original_compile

        def _calibrate():
            return original(self, student, trainset=trainset, valset=valset, **kwargs)

        # A client already records this run on its own account.
        if _gepa_patch._client_owns_optimization.get():
            return _calibrate()
        return _run_tracked_compile(self, student, trainset=trainset, valset=valset, run_original=_calibrate)

    cls.compile = _patched_compile
    _reanchor_patched = True


def unpatch_reanchor() -> None:
    """Restore ``ReAnchor.compile``, ReAnchor's ``calibrate`` and its evidence hook. Idempotent."""
    global _reanchor_patched
    cls = reanchor_class()
    if cls is not None and "_cmpnd_original_compile" in vars(cls):
        cls.compile = cls._cmpnd_original_compile
        del cls._cmpnd_original_compile
    if cls is not None:
        _restore_calibration()
        _restore_evidence_hook()
    _reanchor_patched = False
