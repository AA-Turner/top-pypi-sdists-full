"""dspy_side_questions.SideQuestions patch that records each compile as an optimization run.

SideQuestions searches over a shared list of yes/no side questions with GEPA on a
search split and then compiles one returned program on a held-back check split.
It maps onto the optimization record the same way the hosted optimizer does
(``optimizer/internal/search/side_selection.go``):

- candidates 0..N-1 are GEPA's search candidates, with ``side_questions`` instructions
  and probe trace IDs for each search validation example
- candidate N is the returned check-pass program, with ``@cmpnd/decisions``
  instructions, held-back aggregate score, empty ``val_scores_by_id``, and probe
  trace IDs from the check split
- the iteration after GEPA's search records the check pass: held-back seed score,
  checked score, returned candidate index, and ``decision_evidence`` from
  ``_side_questions_evidence``

``patch_side_questions()`` is invoked lazily from ``cmpnd.auto_instrument()``. When
``dspy-side-questions`` is not installed it installs nothing.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Generator
from contextlib import contextmanager
from typing import Any
from uuid import UUID

from . import _gepa_patch, _side_questions_evidence, context

logger = logging.getLogger(__name__)

_side_questions_patched = False


def side_questions_class() -> Any:
    """``dspy_side_questions.SideQuestions``, or None when the package is not installed."""
    try:
        import dspy_side_questions  # pyright: ignore[reportMissingImports]  # optional dependency
    except ImportError:
        return None
    return getattr(dspy_side_questions, "SideQuestions", None)


def is_side_questions(optimizer: Any) -> bool:
    """Whether ``optimizer`` is a ``dspy_side_questions.SideQuestions`` instance."""
    cls = side_questions_class()
    return cls is not None and isinstance(optimizer, cls)


def _without_cmpnd_callbacks() -> list[Any]:
    import dspy

    from . import callback

    callbacks = dspy.settings.get("callbacks", []) or []
    return [cb for cb in callbacks if not isinstance(cb, callback.CmpndCallback)]


class _CmpndSideQuestionsCallback:
    """SideQuestionsCallback bridge feeding probe traces, phases, and check evidence into OptimizationTracker."""

    def __init__(self, trk: Any) -> None:
        self._tracker = trk
        self._lock = threading.Lock()
        self._probe_traces: dict[tuple[str, tuple[str, ...]], UUID] = {}
        self._searchset: list[Any] = []
        self._metric_calls = 0

    @property
    def metric_calls(self) -> int:
        with self._lock:
            return self._metric_calls

    def on_split(self, event: dict[str, Any]) -> None:
        from .optimizers.tracker import OptimizationTracker

        fit_set = list(event.get("trainset") or [])
        self._searchset = list(event.get("searchset") or [])
        checkset = list(event.get("checkset") or [])

        if fit_set:
            self._tracker._trainset = fit_set
            self._tracker.trainset_size = len(fit_set)
            self._tracker.trainset_hash = OptimizationTracker.compute_valset_hash(fit_set)
        if self._searchset:
            self._tracker._valset = self._searchset
            self._tracker.valset_size = len(self._searchset)
            self._tracker.valset_individual_hash = OptimizationTracker.compute_valset_hash(self._searchset)
        combined = list(fit_set) + list(self._searchset)
        if checkset and checkset != self._searchset:
            combined.extend(checkset)
        if combined:
            self._tracker.dataset_hash = OptimizationTracker.compute_valset_hash(combined)
            self._tracker.valset_hash = self._tracker.dataset_hash
        if checkset:
            self._tracker.config = {
                **(self._tracker.config or {}),
                "checkset_size": len(checkset),
                "checkset_hash": OptimizationTracker.compute_valset_hash(checkset),
            }

    def on_probe(self, event: dict[str, Any]) -> None:
        from . import callback

        raw_id = callback.trace_id(event.get("prediction"))
        if not raw_id:
            return
        try:
            tid = UUID(str(raw_id))
        except ValueError:
            return
        key = (str(event["example_id"]), tuple(event["question_key"]))
        with self._lock:
            self._probe_traces[key] = tid

    @contextmanager
    def phase(self, name: str) -> Generator[None, None, None]:
        if name == "metric":
            with self._lock:
                self._metric_calls += 1
            with context.optimization_phase("metric"):
                yield
            return
        if name == "reflection":
            with context.optimization_phase("reflection"):
                yield
            return
        if name in ("capture", "replay"):
            import dspy

            with dspy.context(callbacks=_without_cmpnd_callbacks()):
                yield
            return
        yield

    def on_check_complete(self, event: dict[str, Any]) -> None:
        from dspy_side_questions.backend import Prober  # pyright: ignore[reportMissingImports]
        from dspy_side_questions.questions import dump_questions  # pyright: ignore[reportMissingImports]

        from .optimizers import tracker

        run = event["run"]
        adapter = event["adapter"]
        checkset = list(event["checkset"])
        kept = list(event["kept"])
        chosen: dict[str, str] = event["chosen"]
        prober = event["prober"]
        student_score = float(event["student_score"])
        selected_score = float(event["selected_score"])
        originals = [run.originals[n] for n in run.names]

        def _lookup_trace(eid: str, q_key: tuple[str, ...]) -> UUID | None:
            with self._lock:
                return self._probe_traces.get((eid, q_key))

        # Attach decision-model probe trace IDs to each GEPA search candidate so
        # search candidates carry real P50 latency and cost per 1k.
        if self._searchset:
            for cand in self._tracker.candidates:
                raw_qs = cand.instructions.get("side_questions", "[]")
                qs = adapter.questions({"side_questions": raw_qs})
                q_key = Prober.request_key(originals + qs)
                trace_ids: list[UUID] = []
                by_id: dict[str, list[UUID]] = {}
                seen: set[UUID] = set()
                for idx, ex in enumerate(self._searchset):
                    tid = _lookup_trace(prober.example_id_of(ex), q_key)
                    if tid is not None:
                        by_id[str(idx)] = [tid]
                        if tid not in seen:
                            seen.add(tid)
                            trace_ids.append(tid)
                if trace_ids:
                    cand.validation_trace_ids = trace_ids
                    cand.validation_trace_ids_by_id = by_id

        # Build decision_evidence and @cmpnd/decisions patch. Uses live trace lookup
        # so fresh probes for pruned kept questions are captured as they run.
        evidence: dict[str, Any] | None = None
        try:
            evidence = _side_questions_evidence.build_evidence(event, trace_lookup=_lookup_trace)
        except Exception:
            logger.warning("side questions check evidence was not measured", exc_info=True)
            evidence = None

        patch_json = _side_questions_evidence.decisions_patch(event)

        # Collect check-pass probe trace IDs after build_evidence so any pruned-list
        # check probes are included in the returned candidate's latency & cost.
        winner_questions = kept if any(chosen[n] == "side_questions" for n in run.names) else []
        winner_key = Prober.request_key(originals + winner_questions)
        check_trace_ids: list[UUID] = []
        seen_check: set[UUID] = set()
        for ex in checkset:
            tid = _lookup_trace(prober.example_id_of(ex), winner_key)
            if tid is not None and tid not in seen_check:
                seen_check.add(tid)
                check_trace_ids.append(tid)

        # Append the returned check candidate after GEPA's search candidates.
        returned_idx = len(self._tracker.candidates)
        total_calls = max(int(self._tracker.total_metric_calls or 0), self.metric_calls)
        returned_cand = tracker.CandidateData(
            candidate_idx=returned_idx,
            instructions={"@cmpnd/decisions": patch_json},
            parent_indices=[],
            discovery_iteration=total_calls,
            val_aggregate_score=selected_score,
            val_scores_by_id={},
            validation_trace_ids=check_trace_ids,
            is_pareto_member=False,
        )
        self._tracker.candidates.append(returned_cand)

        # Record the check pass as the iteration after GEPA's search.
        last_iter = max((int(it.iteration) for it in self._tracker.iterations), default=0)
        check_iter = tracker.IterationData(
            iteration=last_iter + 1,
            candidate_idx=0,
            parent_indices=[0],
            components_updated=["side_questions"],
            eval_batch_size=len(checkset),
            eval_mean_score=tracker.finite(student_score),
            parent_instructions={"side_questions": "[]"},
            proposed_instructions={"side_questions": dump_questions(kept)},
            accepted=True,
            subsample_score_before=tracker.finite(student_score * len(checkset)),
            subsample_score_after=tracker.finite(selected_score * len(checkset)),
            result_candidate_idx=returned_idx,
            decision_evidence=evidence,
        )
        check_iter.finalize()
        self._tracker.write_row(check_iter)

        self._tracker.best_candidate_idx = returned_idx
        self._tracker.best_score = tracker.finite(selected_score)
        self._tracker.total_metric_calls = total_calls
        self._tracker.current_metric_calls = total_calls


def _recorded_config(optimizer: Any) -> dict[str, Any]:
    """SideQuestions settings recorded on the run. Never includes ``log_dir``."""
    return {
        key: value
        for key, value in (
            ("max_questions", getattr(optimizer, "max_questions", None)),
            ("max_proposals", getattr(optimizer, "max_proposals", None)),
            ("reflection_minibatch_size", getattr(optimizer, "minibatch", None)),
            ("check_fraction", getattr(optimizer, "check_fraction", None)),
            ("C", getattr(optimizer, "C", None)),
            ("class_weight", getattr(optimizer, "class_weight", None)),
            ("n_folds", getattr(optimizer, "n_folds", None)),
            ("num_threads", getattr(optimizer, "num_threads", None)),
            ("seed", getattr(optimizer, "seed", None)),
        )
        if value is not None
    }


def _run_tracked_compile(
    optimizer: Any,
    student: Any,
    *,
    trainset: Any,
    valset: Any,
    run_original: Callable[[], Any],
    client_config: Any = None,
    exporter_override: Any = None,
) -> Any:
    """Track one SideQuestions compile: mint a tracker, attach callbacks, run, finalize."""
    import dspy

    from . import callback as dspy_callback
    from . import program_naming
    from .optimizers import gepa_callback, tracker

    trk = tracker.OptimizationTracker(optimizer_type="side_questions", program_name="")
    if client_config is not None:
        trk.project_tags = client_config.project_tags
        trk.program_id = client_config.program_id
    trk._exporter_override = exporter_override

    lm = None
    try:
        lm = dspy.settings.lm
    except Exception:
        pass
    if lm is None:
        # SideQuestions may bind its LM directly on the decision Predict.
        try:
            from dspy_side_questions.program import find_predict  # pyright: ignore[reportMissingImports]

            _, predict = find_predict(student)
            lm = getattr(predict, "lm", None)
        except Exception:
            pass

    tracker.enrich_from_program(
        trk,
        student=student,
        trainset=trainset,
        valset=valset,
        lm=lm,
        reflection_lm=getattr(optimizer, "reflection_lm", None),
        config=_recorded_config(optimizer),
        metric_fn=getattr(optimizer, "metric", None),
    )

    if client_config is None and trk.program_id is None and dspy_callback._declared_program_name() is None:
        trk.generated_program_name = program_naming.generated_program_name(student)

    gepa_cb = gepa_callback.CmpndGEPACallback(trk, defer_finalize=True)
    sq_cb = _CmpndSideQuestionsCallback(trk)

    prior_gepa_kwargs = dict(getattr(optimizer, "gepa_kwargs", None) or {})
    has_observers_attr = hasattr(optimizer, "observers")
    prior_sq_obs: list[Any] | None = list(getattr(optimizer, "observers", None) or []) if has_observers_attr else None

    # Start the run before mutating the optimizer, so a startup failure leaves
    # no callbacks attached to optimizer.gepa_kwargs or optimizer.observers.
    restore_attribution = gepa_cb.start_trace_attribution()
    try:
        existing_gepa_cbs = list(prior_gepa_kwargs.get("callbacks") or [])
        optimizer.gepa_kwargs = {**prior_gepa_kwargs, "callbacks": [*existing_gepa_cbs, gepa_cb]}
        if prior_sq_obs is not None:
            optimizer.observers = [*prior_sq_obs, sq_cb]

        result = run_original()

        trk.capture_compiled_program(result)
        trk.finalize()

        if hasattr(result, "__dict__"):
            result._optimization_run_id = str(trk.optimization_run_id)

        return result

    except BaseException as e:
        trk.total_metric_calls = max(int(trk.total_metric_calls or 0), sq_cb.metric_calls)
        trk.finalize_error(e)
        raise

    finally:
        optimizer.gepa_kwargs = prior_gepa_kwargs
        if has_observers_attr and prior_sq_obs is not None:
            optimizer.observers = prior_sq_obs
        restore_attribution()


def patch_side_questions() -> None:
    """Patch ``SideQuestions.compile`` to record each compile. Idempotent."""
    global _side_questions_patched
    if _side_questions_patched:
        return
    cls = side_questions_class()
    if cls is None:
        return

    cls._cmpnd_original_compile = cls.compile

    def _patched_compile(self, student, *, trainset, teacher=None, valset=None, checkset=None):
        original = type(self)._cmpnd_original_compile

        def _search():
            return original(self, student, trainset=trainset, teacher=teacher, valset=valset, checkset=checkset)

        if _gepa_patch._client_owns_optimization.get():
            return _search()
        return _run_tracked_compile(self, student, trainset=trainset, valset=valset, run_original=_search)

    cls.compile = _patched_compile
    _side_questions_patched = True


def unpatch_side_questions() -> None:
    """Restore ``SideQuestions.compile`` to pristine. Idempotent."""
    global _side_questions_patched
    cls = side_questions_class()
    if cls is not None and "_cmpnd_original_compile" in vars(cls):
        cls.compile = cls._cmpnd_original_compile
        del cls._cmpnd_original_compile
    _side_questions_patched = False
