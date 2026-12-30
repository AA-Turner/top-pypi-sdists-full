"""CmpndGEPACallback - GEPA callback that exports optimization data to cmpnd.

Implements the GEPACallback protocol to capture optimization events without
monkey-patching or wrapper classes. Replaces the monkey-patched
InstrumentedDspyAdapter approach used by TrackedGEPA.

Usage:
    tracker = OptimizationTracker(optimizer_type="gepa", ...)
    callback = CmpndGEPACallback(tracker)
    gepa = dspy.GEPA(gepa_kwargs={"callbacks": [callback]})
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from .. import callback as trace_callback
from .. import context, models
from . import tracker

logger = logging.getLogger(__name__)

# Coalesce mid-run progress emits: a fast student fires
# accept/reject/minibatch/budget events far quicker than the UI needs, so skip a
# non-forced emit within this window of the last one. The terminal flush goes
# through finalize(), not send_progress_update(), so it's never coalesced away.
_EMIT_COALESCE_SECONDS = 1.5


def _output_trace_ids(outputs: Any) -> list[UUID]:
    """Read the trace IDs stamped on a GEPA evaluation's predictions."""
    if isinstance(outputs, dict):
        values = outputs.values()
    elif isinstance(outputs, (list, tuple)):
        values = outputs
    elif outputs is None:
        values = ()
    else:
        values = (outputs,)

    trace_ids: list[UUID] = []
    seen: set[UUID] = set()
    for output in values:
        raw = trace_callback.trace_id(output)
        if not raw:
            continue
        try:
            trace_id = UUID(str(raw))
        except ValueError:
            continue
        if trace_id not in seen:
            seen.add(trace_id)
            trace_ids.append(trace_id)
    return trace_ids


def _read_eval_trace_ids(outputs: Any = None) -> list[UUID]:
    """Claim this evaluation's trace IDs from CmpndCallback.

    CmpndCallback (the DSPy callback) sets _last_eval_trace_ids during
    on_evaluate_end, which fires DURING DspyAdapter.evaluate(). GEPA's
    on_evaluation_end fires AFTER evaluate() returns, so the IDs are
    available by the time we read them here.

    Full-validation evaluations may batch candidates concurrently. Their
    completion order does not have to match GEPA's later callback order, so the
    callback also keeps unclaimed batches. Prediction trace stamps identify the
    exact batch for a candidate. A seed event carries no outputs, but it is the
    first evaluation in a run and safely claims the oldest batch.
    """
    output_ids = _output_trace_ids(outputs)
    try:
        import dspy

        for cb in getattr(dspy.settings, "callbacks", []):
            if hasattr(cb, "_last_eval_trace_ids"):
                pending = getattr(cb, "_unclaimed_eval_trace_ids", None)
                if pending is not None:
                    if output_ids:
                        available = {trace_id for batch in pending for trace_id in batch}
                        claimed = [trace_id for trace_id in output_ids if trace_id in available]
                        if not claimed:
                            return []
                        claimed_set = set(claimed)
                        cb._unclaimed_eval_trace_ids = [
                            remaining
                            for batch in pending
                            if (remaining := [trace_id for trace_id in batch if trace_id not in claimed_set])
                        ]
                    elif pending:
                        claimed = list(pending.pop(0))
                    elif cb._last_eval_trace_ids:
                        # Compatibility with callbacks or tests that only
                        # publish the single legacy batch.
                        claimed = list(cb._last_eval_trace_ids)
                    else:
                        return []

                    claimed_set = set(claimed)
                    cb._last_eval_trace_ids = [
                        trace_id for trace_id in cb._last_eval_trace_ids if trace_id not in claimed_set
                    ]
                    return claimed

                ids = cb._last_eval_trace_ids
                cb._last_eval_trace_ids = []
                return ids
    except Exception:
        pass
    return []


def _trace_ids_by_example(outputs: Any) -> dict[str, list[UUID]]:
    """The trace each validation example's prediction is stamped with, keyed as GEPA keys
    the example's score. An example whose prediction carries no trace has no key."""
    if not isinstance(outputs, dict):
        return {}
    by_example: dict[str, list[UUID]] = {}
    for example, output in outputs.items():
        ids = _output_trace_ids([output])
        if ids:
            by_example[str(example)] = ids
    return by_example


def skip_reason(reason: str, parent: int) -> str:
    """Why an iteration GEPA skipped proposed nothing, as the hosted optimizer words it."""
    if reason == "all_scores_perfect":
        return f"All subsample scores perfect for parent {parent}. Skipping."
    return f"Skipped: {reason}"


class IterationFold:
    """Folds GEPA's callback events into one iteration's row at a time.

    The rules are the hosted optimizer's (`iterationFold` in
    `optimizer/internal/runreport/iteration.go`), so a field means the same thing
    whichever producer wrote it. At most one row is open: an event for another
    iteration leaves the open one first, and ``left`` hears each row as the fold
    leaves it.

    GEPA states every fact the row holds. The parent the iteration reflects on comes
    from ``on_candidate_selected``. An ``on_evaluation_end`` with a ``candidate_idx``
    is that parent's minibatch. One with ``candidate_idx=None`` is the proposal's own
    minibatch when the iteration selected a parent, and a merge's valset subsample
    when it did not, since a merge selects none and runs before the reflective step.
    An accepted proposal's new candidate comes from ``on_candidate_accepted``.
    """

    def __init__(
        self,
        left: Callable[[tracker.IterationData], None],
        now: Callable[[], datetime] | None = None,
    ):
        self._left = left
        self._now = now or (lambda: datetime.now(timezone.utc))
        self.open: tracker.IterationData | None = None
        # Per open row: the parent GEPA selected (its texts), whether the row scored,
        # and the merge's subsample scores.
        self._selected: dict[str, str] | None = None
        self._scored = False
        self._sampled = False

    def observe(self, method: str, event: dict[str, Any]) -> tracker.IterationData | None:
        """Fold one event, and return the row it touched, or None for one about no row."""
        number = event.get("iteration")
        if method == "on_iteration_start":
            return self.row(number)
        if method == "on_candidate_selected":
            row = self.row(number)
            if self._selected is None:
                row.candidate_idx = max(int(event.get("candidate_idx") or 0), 0)
                row.parent_indices = [row.candidate_idx]
                self._selected = dict(event.get("candidate") or {})
            return row
        if method == "on_minibatch_sampled":
            row = self.row(number)
            if not self._sampled:
                self._sampled = True
                row.minibatch_ids = list(event.get("minibatch_ids") or [])
            return row
        if method == "on_evaluation_end":
            return self._evaluated(self.row(number), event)
        if method == "on_evaluation_skipped":
            row = self.row(number)
            if not row.rejection_reason:
                row.rejection_reason = skip_reason(str(event.get("reason") or ""), int(row.candidate_idx))
            return row
        if method == "on_reflective_dataset_built":
            row = self.row(number)
            if not row.reflective_dataset:
                row.reflective_dataset = models._safe_serialize(event.get("dataset") or {})
            if not row.components_updated:
                row.components_updated = list(event.get("components") or [])
            if not row.parent_instructions and self._selected:
                row.parent_instructions = dict(self._selected)
            return row
        if method == "on_proposal_start":
            row = self.row(number)
            if not row.parent_instructions:
                row.parent_instructions = dict(event.get("parent_candidate") or {})
            return row
        if method == "on_proposal_end":
            row = self.row(number)
            if not row.proposed_instructions:
                row.proposed_instructions = dict(event.get("new_instructions") or {})
            return row
        if method == "on_merge_attempted":
            row = self.row(number)
            parents = tracker.normalize_parent_indices(event.get("parent_ids"))
            if parents:
                row.candidate_idx = max(parents[0], 0)
            row.parent_indices = parents
            row.proposed_instructions = dict(event.get("merged_candidate") or {})
            return row
        if method in ("on_candidate_accepted", "on_merge_accepted"):
            row = self.row(number)
            row.accepted = True
            if event.get("new_candidate_idx") is not None:
                row.result_candidate_idx = int(event["new_candidate_idx"])
            if "new_score" in event:
                row.subsample_score_after = tracker.finite(event.get("new_score"))
            return row
        if method == "on_candidate_rejected":
            row = self.row(number)
            row.accepted = False
            row.lead(str(event.get("reason") or ""))
            row.subsample_score_before = tracker.finite(event.get("old_score"))
            row.subsample_score_after = tracker.finite(event.get("new_score"))
            return row
        if method == "on_merge_rejected":
            # GEPA states the merge's verdict without the sums it compared. The merged
            # candidate's sum is its subsample's, which GEPA scored; the parents' sums
            # it states only inside the reason.
            row = self.row(number)
            row.accepted = False
            row.lead(str(event.get("reason") or ""))
            if self._scored and row.eval_scores and all(s is not None for s in row.eval_scores):
                row.subsample_score_after = tracker.finite(sum(s for s in row.eval_scores if s is not None))
            return row
        if method == "on_budget_updated":
            row = self.opened(number)
            remaining = event.get("metric_calls_remaining")
            if row is not None and remaining is not None:
                row.budget_remaining = max(int(remaining), 0)
            return row
        if method == "on_iteration_end":
            row = self.row(number)
            row.finalize(self._now())
            if row.accepted is None:
                row.accepted = bool(event.get("proposal_accepted"))
            self.leave()
            return row
        if method in ("on_optimization_end", "on_error"):
            if method == "on_optimization_end":
                self.leave()
            return None
        return None

    def _evaluated(self, row: tracker.IterationData, event: dict[str, Any]) -> tracker.IterationData:
        scores = list(event.get("scores") or [])
        trace_ids = list(event.get("trace_ids") or [])
        if event.get("candidate_idx") is None:
            if self._selected is not None:
                # The proposal's own minibatch: its sum arrives as the verdict's
                # subsample score, and its rollouts are the iteration's as much as the
                # parent's.
                row.eval_trace_ids.extend(trace_ids)
                row.proposal_eval_trace_ids.extend(trace_ids)
                return row
            # A merge's valset subsample, which GEPA scores before it names the merge.
            parents = tracker.normalize_parent_indices(event.get("parent_ids"))
            if parents:
                row.candidate_idx = max(parents[0], 0)
                row.parent_indices = parents
            if not self._scored:
                self._score(row, scores, trace_ids)
            return row
        if not self._scored:
            self._score(row, scores, trace_ids)
        return row

    def _score(self, row: tracker.IterationData, scores: list[Any], trace_ids: list[UUID]) -> None:
        self._scored = True
        row.eval_scores = [tracker.finite(s) for s in scores]
        row.eval_batch_size = len(scores)
        row.eval_mean_score = tracker.mean(scores)
        row.eval_trace_ids.extend(trace_ids)

    def row(self, number: Any) -> tracker.IterationData:
        """The iteration's row, opened on first mention."""
        n = max(int(number or 0), 0)
        if self.open is not None:
            if self.open.iteration == n:
                return self.open
            self.leave()
        self.open = tracker.IterationData(iteration=n, start_time=self._now())
        self._selected, self._scored, self._sampled = None, False, False
        return self.open

    def opened(self, number: Any) -> tracker.IterationData | None:
        """The open row when it is the iteration's, without opening one."""
        if self.open is None or self.open.iteration != max(int(number or 0), 0):
            return None
        return self.open

    def leave(self) -> None:
        """Leave the open row, handing it to ``left``."""
        row, self.open = self.open, None
        if row is not None:
            self._left(row)

    def cut_short(self) -> None:
        """Leave the open row of an iteration the optimization's failure ended early.

        It ends now and states no verdict, since GEPA reached none. A row that never
        scored is still not written (``left`` decides).
        """
        if self.open is not None:
            self.open.finalize(self._now())
            self.leave()


class CmpndGEPACallback:
    """GEPA callback that records an optimization run on cmpnd.

    Implements GEPA's callback protocol. Each event folds into the run's record
    (``IterationFold``), the live view follows the open row, and the run settles
    when the optimization ends. The callback also:

    - sets and clears the optimization context, so every trace links to the run
    - reads each evaluation's trace ids from CmpndCallback
    - keeps the validated candidates, the Pareto front and the budget for the live view
    - walks the candidates out of GEPA's final state
    - states in the ``log_dir`` sidecar how many record rows GEPA's saved state covers
    """

    def __init__(
        self,
        trk: tracker.OptimizationTracker,
        defer_finalize: bool = False,
        now: Callable[[], datetime] | None = None,
    ):
        self._tracker = trk
        self._defer_finalize = defer_finalize
        self._fold = IterationFold(left=trk.write_row, now=now)
        trk.write_open_row = self._fold.cut_short
        # What GEPA said about candidates as it found them, for the walk at the end:
        # each validation's traces, by example too, the iteration that pushed a
        # candidate off the Pareto front, and the subsample sum an accepted one scored.
        self._validation_trace_ids: dict[int, list[UUID]] = {}
        self._validation_trace_ids_by_id: dict[int, dict[str, list[UUID]]] = {}
        self._displaced: dict[int, int] = {}
        self._subsample_after: dict[int, float] = {}
        # Monotonic time of the last mid-run progress emit (None = none yet),
        # for the _EMIT_COALESCE_SECONDS debounce.
        self._last_progress_emit: float | None = None

    def _maybe_emit_progress(self, force: bool = False) -> None:
        """Send a progress update unless one went out < _EMIT_COALESCE_SECONDS ago."""
        now = time.monotonic()
        if (
            not force
            and self._last_progress_emit is not None
            and (now - self._last_progress_emit) < _EMIT_COALESCE_SECONDS
        ):
            return
        self._last_progress_emit = now
        self._tracker.send_progress_update()

    def _observe(self, method: str, event: dict[str, Any]) -> None:
        """Fold one event into the record, and let the live view follow the row it touched."""
        row = self._fold.observe(method, event)
        if row is not None:
            self._tracker.follow(row)

    def _get_cmpnd_callback(self):
        """Find the CmpndCallback instance from dspy.settings.callbacks."""
        return tracker.active_cmpnd_callback()

    def clear_trace_association_state(self) -> None:
        """Release any DSPy trace batches owned by this optimization."""
        cmpnd_cb = self._get_cmpnd_callback()
        if cmpnd_cb:
            cmpnd_cb._clear_optimization_trace_state()

    def start_trace_attribution(self) -> Callable[[], None]:
        """Reserve and publish this run before compile, then return its cleanup."""
        return tracker.start_trace_attribution(self._tracker)

    def on_optimization_start(self, event: dict[str, Any]) -> None:
        """Handle optimization start: set context and start tracker."""
        try:
            # A previous failed search must not donate its last evaluation batch
            # to this run's seed evaluation.
            self.clear_trace_association_state()

            # Extract budget info from config if available
            config = event.get("config", {})
            if config and hasattr(config, "__dict__"):
                # GEPAConfig object - try to get max_metric_calls
                max_calls = getattr(config, "max_metric_calls", None)
                if max_calls is not None:
                    self._tracker.max_metric_calls = max_calls
            elif isinstance(config, dict):
                max_calls = config.get("max_metric_calls")
                if max_calls is not None:
                    self._tracker.max_metric_calls = max_calls
            if event.get("trainset_size") is not None:
                self._tracker.trainset_size = int(event["trainset_size"])
            if event.get("valset_size") is not None:
                self._tracker.valset_size = int(event["valset_size"])

            # start() runs the synchronous start POST and adopts the
            # server-assigned optimization_run_id. It MUST run before we
            # propagate the id to the context / CmpndCallback, so the id that
            # lands on every in-flight trace is the server's, not a placeholder.
            self._tracker.start()

            context.set_current_optimization_run_id(self._tracker.optimization_run_id)

            # Set on CmpndCallback instance too (thread-safe, unlike ContextVar)
            cmpnd_cb = self._get_cmpnd_callback()
            if cmpnd_cb:
                cmpnd_cb._active_optimization_run_id = self._tracker.optimization_run_id

            # Capture metric identity if provided in event
            metric_fn = event.get("metric_fn")
            if metric_fn is not None and callable(metric_fn):
                from .. import identity

                self._tracker.metric_hash = identity.compute_metric_hash(metric_fn)
                self._tracker.metric_name = getattr(metric_fn, "__name__", None) or str(metric_fn)

            logger.info(
                f"Optimization started: run_id={self._tracker.optimization_run_id}, "
                f"trainset_size={event.get('trainset_size')}, "
                f"valset_size={event.get('valset_size')}"
            )
        except Exception:
            logger.exception("Error in on_optimization_start")
            raise

    def on_state_saved(self, event: dict[str, Any]) -> None:  # pyright: ignore[reportUnusedParameter]  (callback protocol)
        """GEPA saved its state: say in the sidecar how many record rows it covers."""
        try:
            self._tracker.note_checkpoint()
        except Exception:
            logger.exception("Error in on_state_saved")

    def on_iteration_start(self, event: dict[str, Any]) -> None:
        """Open the iteration's row, and take the metric calls GEPA's state has spent.

        A resumed run starts with the calls its checkpoint holds, and the first
        evaluation can take minutes, so a change goes out at once.
        """
        try:
            self._observe("on_iteration_start", event)
            spent = getattr(event.get("state"), "total_num_evals", None)
            if isinstance(spent, int) and spent != self._tracker.current_metric_calls:
                self._tracker.current_metric_calls = max(spent, 0)
                self._maybe_emit_progress(force=True)
        except Exception:
            logger.exception("Error in on_iteration_start")

    def on_candidate_selected(self, event: dict[str, Any]) -> None:
        """GEPA selected the parent the iteration reflects on."""
        try:
            self._observe("on_candidate_selected", event)
        except Exception:
            logger.exception("Error in on_candidate_selected")

    def on_minibatch_sampled(self, event: dict[str, Any]) -> None:
        """GEPA sampled the iteration's minibatch."""
        try:
            self._observe("on_minibatch_sampled", event)
            # GEPA samples one mini-batch per proposal cycle, so a running count is
            # "which mini-batch are we on now" for the live card.
            self._tracker.minibatch_index = (self._tracker.minibatch_index or 0) + 1
            self._maybe_emit_progress()
        except Exception:
            logger.exception("Error in on_minibatch_sampled")

    def on_evaluation_end(self, event: dict[str, Any]) -> None:
        """An evaluation ended: the parent's minibatch, the proposal's, or a merge's subsample."""
        try:
            folded = dict(event)
            folded["trace_ids"] = _read_eval_trace_ids(event.get("outputs"))
            self._observe("on_evaluation_end", folded)
            self._maybe_emit_progress()
        except Exception:
            logger.exception("Error in on_evaluation_end")
            raise

    def on_evaluation_skipped(self, event: dict[str, Any]) -> None:
        """GEPA skipped proposing for the parent, and says why."""
        try:
            self._observe("on_evaluation_skipped", event)
            self._maybe_emit_progress()
        except Exception:
            logger.exception("Error in on_evaluation_skipped")

    def on_reflective_dataset_built(self, event: dict[str, Any]) -> None:
        """GEPA built the reflective dataset it proposes from."""
        try:
            self._observe("on_reflective_dataset_built", event)
        except Exception:
            logger.exception("Error in on_reflective_dataset_built")
            raise

    def on_proposal_start(self, event: dict[str, Any]) -> None:
        """GEPA asked for a proposal on the parent's texts."""
        try:
            self._observe("on_proposal_start", event)
        except Exception:
            logger.exception("Error in on_proposal_start")
            raise

    def on_proposal_end(self, event: dict[str, Any]) -> None:
        """GEPA has the proposal's texts, which go out now rather than at settle."""
        try:
            self._observe("on_proposal_end", event)
            self._maybe_emit_progress()
        except Exception:
            logger.exception("Error in on_proposal_end")
            raise

    def on_merge_attempted(self, event: dict[str, Any]) -> None:
        """GEPA merged two candidates; the iteration's row is the merge's."""
        try:
            self._observe("on_merge_attempted", event)
            self._maybe_emit_progress()
        except Exception:
            logger.exception("Error in on_merge_attempted")

    def on_merge_accepted(self, event: dict[str, Any]) -> None:
        """GEPA kept the merged candidate; ``on_candidate_accepted`` follows."""
        try:
            self._observe("on_merge_accepted", event)
            self._tracker.merges_accepted += 1
        except Exception:
            logger.exception("Error in on_merge_accepted")

    def on_merge_rejected(self, event: dict[str, Any]) -> None:
        """GEPA dropped the merged candidate."""
        try:
            self._observe("on_merge_rejected", event)
            self._tracker.candidates_rejected += 1
            self._tracker.merges_rejected += 1
            self._maybe_emit_progress()
        except Exception:
            logger.exception("Error in on_merge_rejected")

    def on_candidate_accepted(self, event: dict[str, Any]) -> None:
        """GEPA accepted a proposal, which became candidate ``new_candidate_idx``."""
        try:
            self._observe("on_candidate_accepted", event)
            new_idx, new_score = event.get("new_candidate_idx"), tracker.finite(event.get("new_score"))
            if new_idx is not None and new_score is not None:
                self._subsample_after[int(new_idx)] = new_score
            self._tracker.candidates_accepted += 1
            self._maybe_emit_progress()
        except Exception:
            logger.exception("Error in on_candidate_accepted")

    def on_candidate_rejected(self, event: dict[str, Any]) -> None:
        """GEPA rejected a proposal, with the sums its verdict compared."""
        try:
            self._observe("on_candidate_rejected", event)
            self._tracker.candidates_rejected += 1
            self._maybe_emit_progress()
        except Exception:
            logger.exception("Error in on_candidate_rejected")

    def on_budget_updated(self, event: dict[str, Any]) -> None:
        """GEPA spent metric calls."""
        try:
            self._tracker.current_metric_calls = event.get("metric_calls_used", 0)
            remaining = event.get("metric_calls_remaining")
            # GEPA clamps remaining at 0, so once a run spends its budget, used +
            # remaining reads the calls used. Keep the budget from before then.
            if remaining is not None and (remaining > 0 or not self._tracker.max_metric_calls):
                self._tracker.max_metric_calls = self._tracker.current_metric_calls + remaining
            self._observe("on_budget_updated", event)
            # Record every budget tick for the ETA window (unconditional — the
            # rolling estimate wants all samples), but coalesce the emit itself.
            self._tracker.record_budget_sample()
            self._maybe_emit_progress()
        except Exception:
            logger.exception("Error in on_budget_updated")
            raise

    def on_valset_evaluated(self, event: dict[str, Any]) -> None:
        """GEPA validated a candidate: the seed at iteration 0, or an accepted one."""
        try:
            idx = int(event.get("candidate_idx") or 0)
            outputs = event.get("outputs_by_val_id")
            self._validation_trace_ids[idx] = _read_eval_trace_ids(outputs)
            self._validation_trace_ids_by_id[idx] = _trace_ids_by_example(outputs)
            self._tracker.note_validated(
                idx,
                tracker.normalize_parent_indices(event.get("parent_ids")),
                dict(event.get("candidate") or {}),
                event.get("average_score"),
                bool(event.get("is_best_program")),
            )
            self._maybe_emit_progress()
        except Exception:
            logger.exception("Error in on_valset_evaluated")

    def on_pareto_front_updated(self, event: dict[str, Any]) -> None:
        """Note the iteration that pushed each displaced candidate off the Pareto front."""
        try:
            iteration = max(int(event.get("iteration") or 0), 0)
            for idx in event.get("displaced_candidates") or []:
                self._displaced.setdefault(int(idx), iteration)
        except Exception:
            logger.exception("Error in on_pareto_front_updated")

    def on_iteration_end(self, event: dict[str, Any]) -> None:
        """The iteration ended: its row is written, and streams."""
        try:
            self._observe("on_iteration_end", event)
            self._maybe_emit_progress()
        except Exception:
            logger.exception("Error in on_iteration_end")

    def on_optimization_end(self, event: dict[str, Any]) -> None:
        """Walk the candidates out of GEPA's final state and settle the run."""
        try:
            self._observe("on_optimization_end", event)
            self._tracker.best_candidate_idx = event.get("best_candidate_idx")
            self._tracker.total_metric_calls = event.get("total_metric_calls", 0)

            final_state = event.get("final_state")
            if final_state is not None:
                self._extract_candidates_from_state(final_state)
            else:
                logger.warning("on_optimization_end: no final_state in event")

            if self._tracker.best_candidate_idx is not None:
                for c in self._tracker.candidates:
                    if c.candidate_idx == self._tracker.best_candidate_idx:
                        self._tracker.best_score = tracker.finite(c.val_aggregate_score)
                        break

            if not self._defer_finalize:
                cmpnd_cb = self._get_cmpnd_callback()
                if cmpnd_cb:
                    cmpnd_cb._clear_optimization_trace_state()
                context.set_current_optimization_run_id(None)
                self._tracker.finalize()

            logger.info(
                f"Optimization ended: best_idx={self._tracker.best_candidate_idx}, "
                f"best_score={self._tracker.best_score}, "
                f"total_metric_calls={self._tracker.total_metric_calls}, "
                f"iterations={len(self._tracker.iterations)}, "
                f"candidates={len(self._tracker.candidates)}"
            )
        except Exception:
            logger.exception("Error in on_optimization_end")
            raise

    def on_error(self, event: dict[str, Any]) -> None:
        """Log a GEPA error. **Reports nothing about the run's outcome.**

        A recoverable error (``will_continue=True``) never did, and the other arm no
        longer does either. It used to flush a terminal 'failed', which settled runs
        whose optimizer was still working — every later progress report from them then
        answered 404, because the backend was correctly refusing to write a run its own
        producer had declared finished.

        ``will_continue`` is GEPA's statement about *its own control flow past this
        error*, not a statement that the optimization is over. Concretely, in the builds
        this package is used with: ``will_continue`` is ``not raise_on_exception``, dspy
        hardcodes ``raise_on_exception=True`` (``dspy/teleprompt/gepa/gepa.py:629``), and
        the GEPA engine's sole emitter of this event is immediately followed by
        ``raise e`` (``gepa/core/engine.py:598``). So ``on_error(will_continue=False)``
        and ``compile()`` raising are **one event reported twice**.

        Finality therefore belongs to the one place that knows whether ``compile()``
        returned or raised — the compile wrappers' ``except BaseException`` — which is
        also the only place that classifies the failure as reversible (a checkpoint that
        would continue this very run) or final. Reporting here would pre-empt that with
        an answer this callback has no basis to write.
        """
        try:
            exception = event.get("exception")
            iteration = event.get("iteration")
            if event.get("will_continue", False):
                logger.warning(f"GEPA recoverable error at iteration {iteration}: {exception}")
            else:
                logger.error(f"GEPA error at iteration {iteration}: {exception}")
        except Exception:
            logger.exception("Error in on_error")
            raise

    def _extract_candidates_from_state(self, state: Any) -> None:
        """Build one candidate row per candidate of GEPA's final state, as the hosted
        optimizer walks its own.

        GEPAState attributes used:
        - program_candidates: list[dict[str, str]]
        - parent_program_for_candidate: list[list[ProgramIdx | None]]
        - prog_candidate_val_subscores: list[dict[DataId, float]]
        - num_metric_calls_by_discovery: list[int]
        - program_at_pareto_front_valset: dict[DataId, set[ProgramIdx]]
        """
        candidates = getattr(state, "program_candidates", [])
        parents = getattr(state, "parent_program_for_candidate", [])
        val_subscores = getattr(state, "prog_candidate_val_subscores", [])
        discovery_counts = getattr(state, "num_metric_calls_by_discovery", [])
        pareto_front = getattr(state, "program_at_pareto_front_valset", {})

        pareto_members: set[int] = set()
        for _data_id, candidate_set in pareto_front.items():
            if isinstance(candidate_set, (set, frozenset, list, tuple)):
                pareto_members.update(int(c) for c in candidate_set)  # pyright: ignore[reportArgumentType]
        self._tracker.pareto_frontier = sorted(pareto_members)

        self._tracker.candidates = []
        for idx, instructions in enumerate(candidates):
            try:
                subs = val_subscores[idx] if idx < len(val_subscores) else {}
                scores = dict(subs) if isinstance(subs, dict) else {}
                values = list(scores.values())
                aggregate = tracker.mean(values) if values else 0.0
                self._tracker.candidates.append(
                    tracker.CandidateData(
                        candidate_idx=idx,
                        instructions=dict(instructions) if isinstance(instructions, dict) else {},
                        parent_indices=tracker.normalize_parent_indices(parents[idx] if idx < len(parents) else None),
                        discovery_iteration=max(int(discovery_counts[idx]), 0) if idx < len(discovery_counts) else 0,
                        val_aggregate_score=aggregate if aggregate is not None else 0.0,
                        val_subscores=[tracker.finite(v) for v in values],
                        is_pareto_member=idx in pareto_members,
                        val_scores_by_id={str(k): tracker.finite(v) for k, v in scores.items()},
                        validation_trace_ids=list(self._validation_trace_ids.get(idx, [])),
                        validation_trace_ids_by_id=dict(self._validation_trace_ids_by_id.get(idx, {})),
                        displaced_from_pareto_at=self._displaced.get(idx),
                        subsample_score_after=self._subsample_after.get(idx),
                    )
                )
            except Exception:
                logger.exception(f"Error extracting candidate {idx}")

        logger.info(
            f"Extracted {len(self._tracker.candidates)} candidates from GEPAState, {len(pareto_members)} Pareto members"
        )
