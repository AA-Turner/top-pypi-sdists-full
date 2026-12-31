"""Optimization run tracking for GEPA and other optimizers."""

from __future__ import annotations

import json
import logging
import math
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, cast
from uuid import UUID

from .. import configuration, context, helpers, identity, models, program_naming

if TYPE_CHECKING:
    from .. import exporter_http

logger = logging.getLogger(__name__)

# ETA estimate: keep the last N (monotonic_time, current_metric_calls)
# samples and derive a rolling time-per-call over the window. Withhold the ETA
# until at least _ETA_MIN_SAMPLES land so a wild first estimate never shows.
_ETA_WINDOW = 10
_ETA_MIN_SAMPLES = 3

# What a serve that stays unreachable can make the heartbeat hold, as the hosted
# optimizer bounds it; the oldest go first. The streamed rows carry every iteration's
# texts in any case.
_MAX_PENDING_POINTS = 256
_MAX_PENDING_CANDIDATES = 64
_MAX_PENDING_PROPOSALS = 16
# The keys an iteration's texts add to its point.
_PROPOSAL_KEYS = ("parent_instructions", "proposed_instructions", "components_updated")
# How long a checkpoint waits for serve to acknowledge the rows it covers.
_CHECKPOINT_ACK_SECONDS = 30.0
# How long the run's end waits for the record stream's sender to exit once serve holds
# every row: it has nothing left to send, so only a piece still on the wire holds it.
_RECORD_CLOSE_SECONDS = 5.0


def _keep_newest(pending: dict[int, Any], bound: int) -> None:
    """Drop the lowest keys until ``pending`` holds at most ``bound`` entries."""
    while len(pending) > bound:
        del pending[min(pending)]


def normalize_parent_indices(parent_entry: Any) -> list[int]:
    """Normalize one candidate's optimizer parent entry into candidate indices.

    GEPA records parents per candidate as a list — two entries for a merge
    proposal, `[None]` for the seed — while some result shapes give a bare
    index or nothing at all. `None` entries are padding, not edges, so they
    are dropped rather than becoming a parentless-but-present link.
    """
    if parent_entry is None:
        return []
    if isinstance(parent_entry, int):
        return [int(parent_entry)]
    if isinstance(parent_entry, (list, tuple, set, frozenset)):
        entries: list[Any] = list(parent_entry)
        return [int(p) for p in entries if p is not None]
    logger.debug(f"Unknown parent format: {type(parent_entry)} = {parent_entry}")
    return []


def _sanitize_for_json(obj: Any) -> Any:
    """Recursively sanitize an object for JSON serialization.

    Handles numpy types, datetimes, UUIDs, and other common non-serializable types.

    Every string this produces — value, dict key, or stringified fallback — is
    scrubbed of code points a Postgres jsonb column cannot store, because the
    fields it feeds (reflective datasets, instructions, run config, compiled
    program state) are jsonb columns holding raw captured LM text and user
    datasets. It shares ``models._strip_unstorable`` with the trace path rather
    than re-deriving the rule.
    """
    if obj is None:
        return None

    # Handle numpy types (check for numpy without importing)
    obj_type = type(obj).__name__
    obj_module = type(obj).__module__

    if obj_module.startswith("numpy"):
        # numpy scalar types
        if "int" in obj_type.lower():
            return int(obj)
        if "float" in obj_type.lower():
            return float(obj)
        if "bool" in obj_type.lower():
            return bool(obj)
        if "str" in obj_type.lower():
            return models._strip_unstorable(str(obj))
        # numpy arrays
        if hasattr(obj, "tolist"):
            return _sanitize_for_json(obj.tolist())
        # Fallback for other numpy types
        return models._strip_unstorable(str(obj))

    # Handle standard types
    if isinstance(obj, str):
        return models._strip_unstorable(obj)
    if isinstance(obj, (int, float, bool)):
        return obj
    if isinstance(obj, (datetime,)):
        return obj.isoformat()
    if isinstance(obj, UUID):
        return str(obj)
    if isinstance(obj, dict):
        return {models._strip_unstorable(str(k)): _sanitize_for_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize_for_json(item) for item in obj]
    if isinstance(obj, set):
        return [_sanitize_for_json(item) for item in obj]

    # For unknown types, try to convert to string
    try:
        return models._strip_unstorable(str(obj))
    except Exception:
        return None


def stamp(t: datetime) -> str:
    """A time as the hosted optimizer writes one: UTC, RFC 3339, trailing zeros trimmed."""
    t = t.astimezone(timezone.utc)
    text = t.strftime("%Y-%m-%dT%H:%M:%S")
    fraction = f"{t.microsecond:06d}".rstrip("0")
    if fraction:
        text += "." + fraction
    return text + "Z"


def finite(value: Any) -> float | None:
    """``value`` as a float, or None for a value nobody measured (None, NaN, infinite)."""
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return number


def mean(values: list[Any]) -> float | None:
    """The mean of ``values``, or None for no values: a zero would be a score nobody measured."""
    if not values:
        return None
    numbers = [float(v) for v in values if v is not None]
    if len(numbers) != len(values):
        return None
    return finite(sum(numbers) / len(numbers))


@dataclass
class IterationData:
    """One iteration's row of the run record.

    The fields and their meaning are the hosted optimizer's (`IterationRow` in the
    ingest contract): the row says what GEPA's events said about the iteration, and
    leaves out what they did not. A GEPA iteration either reflects on one parent or
    merges two candidates:

    - ``candidate_idx`` is the parent the iteration reflected on, or a merge's first
      parent, and ``parent_indices`` all of them.
    - ``eval_scores``, ``eval_mean_score`` and ``eval_batch_size`` are the parent's
      minibatch, or the merged candidate's valset subsample. None when nothing scored.
    - ``eval_trace_ids`` are every rollout the iteration traced, and
      ``proposal_eval_trace_ids`` the ones of the proposal's own minibatch among them.
    - ``subsample_score_before`` and ``subsample_score_after`` are the sums GEPA's
      verdict compared, and ``result_candidate_idx`` the candidate an accepted
      proposal became.
    """

    iteration: int
    candidate_idx: int = 0
    components_updated: list[str] = field(default_factory=list)

    eval_batch_size: int = 0
    eval_scores: list[float | None] = field(default_factory=list)
    eval_mean_score: float | None = None
    eval_trace_ids: list[UUID] = field(default_factory=list)
    proposal_eval_trace_ids: list[UUID] = field(default_factory=list)
    proposer_trace_ids: list[UUID] = field(default_factory=list)

    # Structure: {component_name: [{Inputs: ..., Generated Outputs: ..., Feedback: ...}]}
    reflective_dataset: dict[str, list[dict[str, Any]]] = field(default_factory=dict)

    parent_indices: list[int] = field(default_factory=list)
    parent_instructions: dict[str, str] = field(default_factory=dict)
    proposed_instructions: dict[str, str] = field(default_factory=dict)

    start_time: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    end_time: datetime | None = None
    duration_ms: int = 0

    accepted: bool | None = None
    # "" when the row has nothing to say, as the hosted optimizer writes it.
    rejection_reason: str | None = None
    minibatch_ids: list[Any] = field(default_factory=list)
    budget_remaining: int | None = None

    subsample_score_before: float | None = None
    subsample_score_after: float | None = None
    result_candidate_idx: int | None = None

    # A ReAnchor iteration's summary of the calls it fitted its output on
    # (``cmpnd._reanchor_evidence``). Sent only when set.
    decision_evidence: dict[str, Any] | None = None

    def finalize(self, ended: datetime | None = None) -> None:
        """End the row: stamp its end and duration, and take the mean of its scores."""
        self.end_time = ended or datetime.now(timezone.utc)
        if self.start_time:
            self.duration_ms = max(int((self.end_time - self.start_time).total_seconds() * 1000), 0)
        if self.eval_scores and self.eval_mean_score is None:
            self.eval_mean_score = mean(self.eval_scores)

    def say(self, line: str) -> None:
        """Add one line to the row's reason, after what it already says."""
        self.rejection_reason = f"{self.rejection_reason}; {line}" if self.rejection_reason else line

    def lead(self, line: str) -> None:
        """Put a verdict's reason ahead of what the row already says."""
        self.rejection_reason = f"{line}; {self.rejection_reason}" if self.rejection_reason else line

    def to_api_dict(self) -> dict[str, Any]:
        """The row as the ingest contract's `IterationRow`, key for key the hosted optimizer's."""
        data: dict[str, Any] = {
            "iteration_number": int(self.iteration),
            "candidate_idx": int(self.candidate_idx),
            "components_updated": _sanitize_for_json(list(self.components_updated)),
            "eval_batch_size": int(self.eval_batch_size),
            "eval_scores": [finite(s) for s in self.eval_scores],
            "eval_mean_score": finite(self.eval_mean_score),
            "eval_trace_ids": [str(t) for t in self.eval_trace_ids],
            "proposal_eval_trace_ids": [str(t) for t in self.proposal_eval_trace_ids],
            "proposer_trace_ids": [str(t) for t in self.proposer_trace_ids],
            "reflective_dataset": _sanitize_for_json(self.reflective_dataset),
            "parent_indices": [int(p) for p in self.parent_indices],
            "parent_instructions": _sanitize_for_json(self.parent_instructions),
            "proposed_instructions": _sanitize_for_json(self.proposed_instructions),
            "start_time": stamp(self.start_time) if self.start_time else None,
            "end_time": stamp(self.end_time) if self.end_time else None,
            "duration_ms": int(self.duration_ms),
            "accepted": self.accepted,
            "rejection_reason": _sanitize_for_json(self.rejection_reason or ""),
            "minibatch_ids": [_sanitize_for_json(x) for x in self.minibatch_ids],
            "budget_remaining": self.budget_remaining,
            "subsample_score_before": finite(self.subsample_score_before),
            "subsample_score_after": finite(self.subsample_score_after),
            "result_candidate_idx": self.result_candidate_idx,
        }
        if self.decision_evidence is not None:
            data["decision_evidence"] = _sanitize_for_json(self.decision_evidence)
        return data


@dataclass
class CandidateData:
    """One candidate of the run record, as the hosted optimizer's `CandidateRow` holds it.

    Indices are into this run's candidate list: serve mints the candidate ids, so an
    index is the only lineage a producer can name. ``parent_indices`` is the full
    parent list, two for a GEPA merge, and serve derives the mutation type and the
    generation from it.
    """

    candidate_idx: int
    instructions: dict[str, str]  # component_name -> instruction text
    # The first parent, kept for the call sites that name one; parent_indices is sent.
    parent_idx: int | None = None
    parent_indices: list[int] = field(default_factory=list)
    # GEPA's num_metric_calls_by_discovery: the metric calls the run had spent when the
    # candidate was found.
    discovery_iteration: int = 0

    # The mean of the candidate's validation scores, 0.0 when it has none.
    val_aggregate_score: float = 0.0
    val_subscores: list[float | None] = field(default_factory=list)
    is_pareto_member: bool = False
    val_scores_by_id: dict[str, float | None] = field(default_factory=dict)
    # The traces of the candidate's full validation, and the same by example.
    validation_trace_ids: list[UUID] = field(default_factory=list)
    validation_trace_ids_by_id: dict[str, list[UUID]] = field(default_factory=dict)
    # The iteration whose new candidate pushed this one off the Pareto front.
    displaced_from_pareto_at: int | None = None
    # The minibatch sum this candidate scored when GEPA accepted it.
    subsample_score_after: float | None = None

    def __post_init__(self) -> None:
        """Reconcile the two parent forms so both are always populated."""
        self.parent_indices = normalize_parent_indices(self.parent_indices)
        if not self.parent_indices and self.parent_idx is not None:
            self.parent_indices = [int(self.parent_idx)]
        self.parent_idx = self.parent_indices[0] if self.parent_indices else None

    def to_api_dict(self) -> dict[str, Any]:
        """The candidate as the ingest contract's `CandidateRow`, key for key the hosted optimizer's."""
        return {
            "candidate_idx": int(self.candidate_idx),
            "parent_indices": [int(p) for p in self.parent_indices],
            "instructions": _sanitize_for_json(self.instructions),
            "discovery_iteration": int(self.discovery_iteration),
            "val_aggregate_score": finite(self.val_aggregate_score),
            "val_subscores": [finite(s) for s in self.val_subscores],
            "is_pareto_member": bool(self.is_pareto_member),
            "val_scores_by_id": _sanitize_for_json({str(k): finite(v) for k, v in self.val_scores_by_id.items()}),
            "validation_trace_ids": [str(t) for t in self.validation_trace_ids],
            "validation_trace_ids_by_id": _sanitize_for_json(
                {str(k): [str(t) for t in v] for k, v in self.validation_trace_ids_by_id.items() if v}
            ),
            "displaced_from_pareto_at": self.displaced_from_pareto_at,
            "subsample_score_after": finite(self.subsample_score_after),
        }


class OptimizationTracker:
    """Tracks a GEPA (or other optimizer) optimization run.

    Records a run the way the hosted optimizer does (`optimizer/internal/runreport`):
    the same rows and candidates with the same meaning per field, the same live view,
    and the same delivery. start() opens the run and its record. Each row streams to
    serve when its iteration ends (`POST /api/v1/optimizations/{id}/iterations`), the
    progress heartbeat carries the open row and the validated candidates, and
    finalize() settles the run with the candidates and scalars, stating how many rows
    streamed. An exporter that takes only whole records gets the rows in the settle.

    Usage:
        tracker = OptimizationTracker(optimizer_type="gepa", program_name="MyProgram")
        callback = CmpndGEPACallback(tracker)  # folds GEPA's events into the record
        dspy.GEPA(..., gepa_kwargs={"callbacks": [callback]}).compile(...)
    """

    def __init__(
        self,
        optimizer_type: str,
        program_name: str,
        config: dict[str, Any] | None = None,
        model_name: str = "",
        reflection_model_name: str = "",
        valset_hash: str = "",
        component_signature_hash: str = "",
    ):
        # The SDK no longer mints this id. It stays None until start()
        # runs the synchronous start POST and adopts the id assigned by the
        # component behind the exporter (serve/observe, or deploy in-Lambda).
        self.optimization_run_id: str | None = None
        self.optimizer_type = optimizer_type
        self.program_name = program_name
        # Snapshot project_tags at construction time to avoid reconfigure races in async export
        self.project_tags = configuration._current_project_tags()
        # The program the run optimizes, snapshotted like project_tags. None
        # declares none, and the key is then left off the run upsert.
        self.program_id: str | None = configuration._current_program_id()
        # The name the SDK generated for the program, for a run that declares neither a
        # program id nor a program name (`program_naming`). The run resolves it when it
        # is first sent, on the caller's thread, and carries the id serve gives.
        self.generated_program_name: str | None = None
        # A client's optimize_program sets this to its own pooled transport, so the
        # run record is published on the client's account (its endpoint + key)
        # rather than the process-global exporter. None means the global exporter.
        self._exporter_override: exporter_http.BatchExporter | None = None
        self.config = config or {}
        self.model_name = model_name
        self.reflection_model_name = reflection_model_name
        self.valset_hash = valset_hash
        self.dataset_hash = ""  # combined hash for run grouping
        self.trainset_hash = ""  # individual trainset hash
        self.valset_individual_hash = ""  # individual valset hash
        self.component_signature_hash = component_signature_hash  # SHA256[:16] for model sweep grouping
        self.start_time = datetime.now(timezone.utc)

        # The record: every row written so far, in order, and the candidates once the
        # run ends. The rows stay here after they stream, so a row serve lost is sent
        # again from its sequence.
        self.iterations: list[IterationData] = []
        self.candidates: list[CandidateData] = []

        # Where the rows stream (`cmpnd_ingest.record_stream.RecordStream`), once
        # start() opens it, and how many of `iterations` were handed to it. None for an
        # exporter that takes only whole records, which then carry the rows.
        self._record: Any = None
        self._rows_streamed: int = 0
        # Writes the iteration row a callback's fold holds open, at a failure that
        # ends the optimization before the iteration does. Set by the GEPA callback.
        self.write_open_row: Callable[[], None] | None = None

        # Status
        self.status = "running"
        self.error_message: str | None = None
        self.end_time: datetime | None = None

        # Final results. best_score is the best candidate's validation score, None
        # until a validation pass names a best candidate.
        self.best_candidate_idx: int | None = None
        self.best_score: float | None = None
        self.total_metric_calls: int = 0
        self.pareto_frontier: list[int] = []

        # Progress tracking
        self.max_metric_calls: int = 0  # Total budget
        self.current_metric_calls: int = 0  # Running count
        self._started: bool = False  # Whether start() has been called
        self._finalized: bool = False  # Whether finalize() has been called

        # The live view, which the progress heartbeat carries as the hosted optimizer's
        # does: running tallies, and every iteration point, proposal and candidate no
        # delivered patch has carried yet. An iteration's point is its row as far as it
        # has got, so a watcher sees mid-run what the record says once the run settles.
        self.candidates_accepted: int = 0
        self.candidates_rejected: int = 0
        # The merge verdicts the two tallies above include.
        self.merges_accepted: int = 0
        self.merges_rejected: int = 0
        self.minibatch_index: int | None = None
        self.iterations_scored: int = 0
        self._last_scored: int = -1
        self._best_mean: float = 0.0
        self._staged: dict[str, Any] | None = None
        self._texts_iteration: int = -1
        self._pending_lock = threading.Lock()
        self._pending_points: dict[int, dict[str, Any]] = {}
        self._pending_proposals: dict[int, dict[str, Any]] = {}
        self._pending_candidates: dict[int, dict[str, Any]] = {}
        # Rolling (monotonic_time, current_metric_calls) samples for the ETA.
        self._budget_samples: list[tuple[float, int]] = []

        # What the whole run decided, as a JSON object with a `kind`, for an optimizer whose
        # result is not a score per iteration. None sends none.
        self.decision_evidence: dict[str, Any] | None = None
        # Held while an update of the open run is sent, and while the run closes, so an
        # update never lands on serve after the closing record.
        self._update_lock = threading.Lock()

        # Compiled program state (JSON from dump_state)
        self.compiled_program_state: dict[str, Any] | None = None

        # Link to the optimization run whose output was used as this run's starting program
        self.compiled_from_run_id: str | None = None

        # Metric identity
        self.metric_name: str | None = None
        self.metric_hash: str | None = None

        # Which components' candidate values are source code, keyed as the candidate is
        # (see `code_component_types`). Empty for a program with no `dspy.Flex`.
        self.component_types: dict[str, str] = {}

        # Optional train/val sets attached by callers (gepa.py / auto_instrument())
        # so finalize() can build the datasets payload. Duck-typed today.
        self._trainset: list[Any] | None = None
        self._valset: list[Any] | None = None
        # The sizes of the sets the optimizer scored, sent only when an optimizer states
        # them. A ReAnchor run scores its valset only when one is given.
        self.trainset_size: int | None = None
        self.valset_size: int | None = None

        logger.info(
            f"OptimizationTracker started: {optimizer_type} on {program_name}, run_id={self.optimization_run_id}"
        )

    def _active_exporter(self) -> exporter_http.BatchExporter | None:
        """The exporter this run publishes through: a client's override, else global."""
        if self._exporter_override is not None:
            return self._exporter_override
        from .. import exporter

        # The process sink is the HTTP exporter wherever an optimization is tracked: a
        # worker kernel, whose sink is not, runs rollouts and tracks no optimization.
        return cast("exporter_http.BatchExporter | None", exporter.get_exporter())

    @staticmethod
    def compute_valset_hash(valset: list[Any]) -> str:
        """Compute a deterministic hash from validation set examples.

        This hash is used to identify runs that used the same validation set,
        enabling meaningful score comparisons across different model configurations.

        Args:
            valset: List of DSPy Example objects

        Returns:
            16-character hex hash of the validation set inputs
        """
        return identity.compute_valset_hash(valset)

    def write_row(self, row: IterationData) -> None:
        """Write a row its iteration left: keep it, and stream it once start() opened the record.

        A row that never scored is not written and not counted, as the hosted optimizer
        writes none: an iteration that ended before anything scored says nothing a row
        could hold.
        """
        if row.eval_mean_score is None:
            return
        self.iterations.append(row)
        self._stream_rows()

    def _stream_rows(self) -> None:
        """Hand the record stream every row it has not had yet, in order."""
        if self._record is None:
            return
        while self._rows_streamed < len(self.iterations):
            self._record.append(self.iterations[self._rows_streamed].to_api_dict())
            self._rows_streamed += 1

    def rows_covered(self, timeout: float | None = None) -> int | None:
        """How many record rows the rows written so far cover, for a checkpoint to state.

        A run continued from the checkpoint rewinds its record to this count, as the
        hosted optimizer's does: serve keeps the rows it holds below it, so a row serve
        acknowledged after ``timeout`` ran out still stays. Waits up to ``timeout`` for
        serve to acknowledge them first, so a process that dies soon after has delivered
        them. None while no record streams.
        """
        if self._record is None:
            return None
        self._stream_rows()
        self._record.flush(timeout)
        return self._record.written()

    def follow(self, row: IterationData) -> None:
        """Stage an iteration's point for the heartbeat when its row changed what it says.

        The point is the row as far as it has got, and its texts ride it once the row
        holds a proposal, or once the iteration ends without one. A row that never scored
        has no point, as the record writes no row for it.
        """
        if row.eval_mean_score is None:
            return
        number = int(row.iteration)
        if number != self._last_scored:
            self._last_scored = number
            self.iterations_scored += 1
            self._best_mean = max(self._best_mean, float(row.eval_mean_score))
            self._staged = None
        point = self._point_of(row)
        if self._staged != point:
            self._staged = point
            with self._pending_lock:
                self._pending_points[number] = point
                proposal = self._pending_proposals.get(number)
                if proposal is not None:
                    proposal["point"] = point
                _keep_newest(self._pending_points, _MAX_PENDING_POINTS)
        ended = row.end_time is not None
        if self._texts_iteration != number and (row.proposed_instructions or (ended and row.parent_instructions)):
            with self._pending_lock:
                self._pending_proposals[number] = {
                    "parent_instructions": _sanitize_for_json(row.parent_instructions),
                    "proposed_instructions": _sanitize_for_json(row.proposed_instructions),
                    "components_updated": list(row.components_updated),
                    "point": point,
                }
                _keep_newest(self._pending_proposals, _MAX_PENDING_PROPOSALS)
            self._texts_iteration = number

    def _point_of(self, row: IterationData) -> dict[str, Any]:
        """The row's point: every field serve stores from a point, the texts aside, and
        what the row has not learned yet left out."""
        point: dict[str, Any] = {
            "iteration_number": int(row.iteration),
            "eval_mean_score": float(row.eval_mean_score or 0.0),
            "best_so_far": self._best_mean,
            "candidate_idx": int(row.candidate_idx),
            "eval_batch_size": int(row.eval_batch_size),
        }
        if row.parent_indices:
            point["parent_indices"] = [int(p) for p in row.parent_indices]
        if row.eval_trace_ids:
            point["eval_trace_ids"] = [str(t) for t in row.eval_trace_ids]
        if row.accepted is not None:
            point["accepted"] = row.accepted
        if row.rejection_reason:
            point["rejection_reason"] = _sanitize_for_json(row.rejection_reason)
        if finite(row.subsample_score_before) is not None:
            point["subsample_score_before"] = finite(row.subsample_score_before)
        if finite(row.subsample_score_after) is not None:
            point["subsample_score_after"] = finite(row.subsample_score_after)
        if row.result_candidate_idx is not None:
            point["result_candidate_idx"] = int(row.result_candidate_idx)
        if row.end_time is not None:
            point["end_time"] = stamp(row.end_time)
            point["duration_ms"] = int(row.duration_ms)
        return point

    def note_validated(
        self, candidate_idx: int, parents: list[int], instructions: dict[str, str], score: Any, is_best: bool
    ) -> None:
        """Hold a candidate GEPA just validated for the heartbeat, and its score as the
        best when GEPA names it the best candidate."""
        if is_best and finite(score) is not None:
            self.best_score = finite(score)
        candidate: dict[str, Any] = {
            "candidate_idx": max(int(candidate_idx), 0),
            "parent_indices": [int(p) for p in parents],
            "instructions": _sanitize_for_json(instructions),
        }
        if finite(score) is not None:
            candidate["val_aggregate_score"] = finite(score)
        with self._pending_lock:
            self._pending_candidates[candidate["candidate_idx"]] = candidate
            _keep_newest(self._pending_candidates, _MAX_PENDING_CANDIDATES)

    def capture_compiled_program(self, program: Any) -> None:
        """Capture the compiled program state.

        Called after optimization completes with the optimized program.
        Uses DSPy's dump_state() to serialize the program to JSON.
        """
        if program is None:
            return

        try:
            if hasattr(program, "dump_state"):
                self.compiled_program_state = program.dump_state(json_mode=True)
                logger.info(f"Captured compiled program state: {len(self.compiled_program_state or {})} parameters")
            else:
                logger.warning(f"Program {type(program).__name__} does not have dump_state method")
        except Exception as e:
            logger.warning(f"Failed to capture compiled program state: {e}")

    def set_error(self, exception: BaseException) -> None:
        """Mark the optimization run as failed (in-memory only).

        ``BaseException`` and not ``Exception``: a backend that rejected a model request
        reports it as a failure that deliberately does not derive from ``Exception``,
        since that is the only thing gepa's and dspy's blanket ``except Exception``
        clauses do not swallow. A run that ended is a run that has to be recorded as
        ended, whichever base class carried the reason.
        """
        self.status = "failed"
        self.error_message = str(exception)
        self.end_time = datetime.now(timezone.utc)
        logger.error(f"Optimization failed: {exception}")

    def set_interrupted(self, exception: BaseException) -> None:
        """Mark the run as stopped-but-continuable (in-memory only).

        ``interrupted`` is **not terminal**: the run row stays writable, keeps its
        run credential, and any delivered progress report revives it to ``running``.
        So ``end_time`` stays unset — a run that is not over has not ended — and the
        reason travels in ``error_message``, which on a run that is still open reads
        as *why this run is not progressing*, which is what it is.

        ``BaseException`` for the reason ``set_error`` documents. The reason is never
        allowed to be empty: a bare ``KeyboardInterrupt`` stringifies to ``""``, and a
        stopped run whose stated reason is blank reads as a run with no reason at all,
        so fall back to the exception's type name.
        """
        self.status = "interrupted"
        self.error_message = str(exception) or type(exception).__name__
        self.end_time = None

    def _failure_is_reversible(self) -> bool:
        """Whether a re-run would continue **this** run, making a failure now reversible.

        The predicate is exactly the one ``start()``'s resume path acts on: a later
        ``compile()`` re-adopts a run id only when ``resume.read_resumable`` hands one
        back for this ``log_dir``, and only *that* id continues this run.

        A gepa checkpoint on its own is not enough. With the sidecar missing,
        unreadable, or naming another run, gepa's state is continued under a
        **different** run id and this run would be left open forever on a promise
        nothing can keep. No ``log_dir``, no checkpoint, no readable sidecar, or a
        foreign run id therefore all mean the failure is final for this run.
        """
        from . import resume

        log_dir = self.config.get("log_dir") if self.config else None
        if not log_dir or not self.optimization_run_id:
            return False
        readopted = resume.read_resumable(log_dir, self.program_id)
        return readopted is not None and readopted[0] == self.optimization_run_id

    def finalize_error(self, exception: BaseException) -> None:
        """Report a failure, and decide from the evidence whether it settles the run.

        Two classes, told apart by ``_failure_is_reversible``:

        - **Reversible** — a resumable checkpoint names this run, so the work survived
          the process and a re-run against the same ``log_dir`` continues *this* run.
          Reported ``interrupted``: open, not progressing, resumable. Deliberately does
          **not** finalize, so a run that outlives this failure can still complete, and
          a later failure is classified afresh.
        - **Irreversible** — nothing on disk would re-adopt this run, so its row has to
          transition or the program page shows a perpetual in-progress optimization.
          Terminal ``failed``, and finalized: mutually exclusive with ``finalize()`` via
          the shared ``_finalized`` guard, whichever fires first.

        A terminal verdict is an answer and is never overwritten, which is the one early
        return here. Short of that, **classification re-runs on every call** — there is
        no "already reported" short circuit, because the answer is a property of the
        disk at the moment of asking. A second reversible failure re-reports; a second
        failure whose checkpoint has since vanished settles.

        Either report is best-effort: a failure to export is logged, never raised, so it
        cannot mask the optimizer exception the caller is about to re-raise.
        """
        if self._finalized:
            return
        # The iteration the failure cut short scored, and its row would otherwise never
        # leave the fold: write it, so the closing record holds what was measured.
        if self.write_open_row is not None:
            try:
                self.write_open_row()
            except Exception:
                logger.exception("Failed to write the interrupted iteration's row")

        if self._failure_is_reversible():
            # An update being sent still says "running", so it must land before this report.
            with self._update_lock:
                self.set_interrupted(exception)
                logger.warning(
                    "Optimization interrupted (%s) and still resumable: re-run against log_dir=%s to continue run %s",
                    self.error_message,
                    self.config.get("log_dir"),
                    self.optimization_run_id,
                )
                self._flush_interrupted()
            return

        with self._update_lock:
            self._finalized = True
        self.set_error(exception)
        try:
            self._flush_terminal()
        except Exception:
            logger.exception("Failed to export terminal 'failed' optimization run")

    def _flush_interrupted(self) -> None:
        """Report the interrupted run to the backend. Blocking, best-effort.

        A **settle**, not a progress report: every row streams first, and the settle
        carries the candidates and states how many rows serve holds. That is what
        someone debugging a stopped optimization wants, and a narrow progress report
        carries none of it. A later attempt rewinds the record to the rows its
        checkpoint covers and builds on them.

        On the **blocking** path rather than the queued one, because this is the last
        thing the process says before the optimizer exception re-raises, and the queue
        is drained by a background thread that may not get another turn.

        Addressing follows ``_flush_terminal``'s rule for a started run: without an id,
        start()'s create raised and there is no backend run to annotate, so skip rather
        than address a missing ("None") id. Unlike ``_flush_terminal`` there is no
        never-started arm — ``_failure_is_reversible`` already requires an id, since
        only an id a sidecar names can be continued.
        """
        exp = self._active_exporter()
        if not exp:
            logger.warning("No exporter available, interrupted optimization run not exported")
            return
        if not self.optimization_run_id:
            logger.error("optimization run has no id (start export failed); interrupted run not reported")
            return
        try:
            self._close_record()
            exp.export_optimization_run(self)
        except Exception:
            logger.exception("Failed to export interrupted optimization run")

    def start(self) -> None:
        """Send initial optimization run record with status='running'.

        This creates the record in the backend so progress can be tracked
        before optimization completes.
        """
        if self._started:
            return
        self._started = True

        from . import resume

        exp = self._active_exporter()
        if not exp:
            logger.debug("No exporter available, optimization start not exported")
            return
        self._resolve_generated_program(exp)

        # A GEPA job resumed from the same log_dir is one continuous
        # run. If a prior run left a checkpoint + our run_id sidecar, re-adopt
        # that id (and its original start_time, so duration stays cumulative)
        # instead of minting a fresh row. Jobs without a log_dir stay per-run.
        log_dir = self.config.get("log_dir") if self.config else None
        readopted = resume.read_resumable(log_dir, self.program_id) if log_dir else None
        if readopted is not None:
            self.optimization_run_id, prior_start = readopted
            if prior_start is not None:
                self.start_time = prior_start
            self._publish_program()
            assert log_dir is not None
            self._open_record(exp, resumed=True, covered=resume.read_record_rows(log_dir))
            logger.info(f"Resuming optimization run: run_id={self.optimization_run_id} (log_dir={log_dir})")
            return

        # The SDK doesn't mint — the component behind the exporter
        # assigns the id and returns it; adopt it before any trace ships.
        assigned = exp.export_optimization_start(self)
        if assigned:
            self.optimization_run_id = assigned
        self._publish_program()
        self._open_record(exp, resumed=False, covered=None)
        # Persist the id so a later resume of the same log_dir re-adopts it.
        if log_dir and self.optimization_run_id:
            resume.write_run_id(
                log_dir,
                self.optimization_run_id,
                self.program_id,
                self.start_time,
                record_rows=0 if self._record is not None else None,
            )
        logger.info(
            f"Started optimization tracking: run_id={self.optimization_run_id}, "
            f"max_metric_calls={self.max_metric_calls}"
        )

    def _open_record(self, exp: Any, *, resumed: bool, covered: int | None) -> None:
        """Open the stream this run's rows go to, as the hosted optimizer's do.

        A fresh run's record is attempt 0 from sequence 0. A run continued from a
        ``log_dir`` checkpoint begins a new attempt, which rewinds the record to the
        ``covered`` rows the checkpoint states and refuses every later write of the
        attempts before it. A checkpoint that states no rows was written by a run whose
        rows went in whole records, and this run keeps sending them that way, as it does
        for an exporter without a record stream and a serve without the routes.
        """
        if not self.optimization_run_id or not hasattr(exp, "open_optimization_record"):
            return
        attempt, next_sequence = 0, 0
        if resumed:
            if covered is None:
                return
            try:
                attempt, next_sequence = exp.begin_optimization_record_attempt(self.optimization_run_id, covered)
            except Exception as e:
                logger.warning("cmpnd: run %s continues with whole records (%s)", self.optimization_run_id, e)
                return
        self._record = exp.open_optimization_record(
            self.optimization_run_id, attempt=attempt, next_sequence=next_sequence
        )

    def note_checkpoint(self) -> None:
        """Say in the ``log_dir`` sidecar how many record rows GEPA's saved state covers.

        GEPA saves its state at the top of each iteration, after every earlier
        iteration's row was written, so the state covers every row written so far. The
        count waits briefly for serve to acknowledge them, and states every row the state
        covers whether or not serve acknowledged it by then: a resumed run rewinds to the
        smaller of that count and the rows serve holds, so it never drops a row the state
        covers. Best-effort, like the sidecar.
        """
        from . import resume

        log_dir = self.config.get("log_dir") if self.config else None
        if not log_dir or not self.optimization_run_id:
            return
        covered = self.rows_covered(timeout=_CHECKPOINT_ACK_SECONDS)
        if covered is None:
            return
        resume.write_run_id(log_dir, self.optimization_run_id, self.program_id, self.start_time, record_rows=covered)

    def send_progress_update(self) -> None:
        """Send a progress update to the backend.

        Call this periodically during optimization to update the progress bar.
        """
        if not self._started:
            return

        exp = self._active_exporter()
        if exp:
            exp.export_optimization_progress(self)
            progress_pct = 0.0
            if self.max_metric_calls > 0:
                progress_pct = (self.current_metric_calls / self.max_metric_calls) * 100
            logger.debug(
                f"Progress update: {self.current_metric_calls}/{self.max_metric_calls} "
                f"({progress_pct:.1f}%), best_score={self.best_score}"
            )

    def send_record_update(self) -> bool:
        """Write the open run's record to serve again, with its present ``decision_evidence``.

        For an optimizer whose page follows more than the progress patch's counters. The
        write carries the run and its candidates. It leaves out the datasets, which the
        first and the closing record send. Blocking, so call it from a background thread.

        Returns whether serve took the update, and never raises. An update after the run
        closed, or before it has an id, sends nothing. The closing record and
        the report of an interruption wait for an update being sent, so an older update
        never replaces them. A run that streams
        iteration rows sends no update, because serve reads a whole record as a full
        replacement of its rows.
        """
        with self._update_lock:
            exp = self._active_exporter()
            if self._finalized or not self.optimization_run_id or exp is None:
                return False
            if self.iterations:
                logger.warning("cmpnd: a run with iteration rows sends no record update")
                return False
            try:
                exp.export_optimization_run(_OpenRunRecord(self))
            except Exception as e:
                logger.warning("cmpnd: optimization run %s was not updated (%s)", self.optimization_run_id, e)
                return False
            return True

    def record_budget_sample(self) -> None:
        """Snapshot (monotonic_time, current_metric_calls) for the rolling ETA.

        Called from the budget callback after current_metric_calls advances;
        kept to the last _ETA_WINDOW samples so the estimate tracks recent pace.
        """
        self._budget_samples.append((time.monotonic(), self.current_metric_calls))
        if len(self._budget_samples) > _ETA_WINDOW:
            self._budget_samples = self._budget_samples[-_ETA_WINDOW:]

    def _eta_seconds(self) -> int | None:
        """Projected remaining seconds = remaining metric-calls × rolling
        time-per-call. None until the window holds enough samples spanning real
        call progress (never a wild first estimate)."""
        if self.max_metric_calls <= 0:
            return None
        samples = self._budget_samples
        if len(samples) < _ETA_MIN_SAMPLES:
            return None
        t0, c0 = samples[0]
        t1, c1 = samples[-1]
        calls_delta = c1 - c0
        time_delta = t1 - t0
        if calls_delta <= 0 or time_delta <= 0:
            return None
        remaining = self.max_metric_calls - self.current_metric_calls
        if remaining <= 0:
            return 0
        return int(remaining * (time_delta / calls_delta))

    def to_progress_dict(self) -> dict[str, Any]:
        """The progress patch as the hosted optimizer's heartbeat builds it.

        The counters, and every iteration point, proposal and candidate no delivered
        patch has carried yet. A pending proposal's texts ride its iteration's point.
        The exporter builds the patch when the run's previous one has landed or failed
        and acknowledges it through ``mark_progress_delivered``, so a patch never repeats
        what a delivered one carried.
        """
        elapsed_ms = 0
        if self.start_time:
            elapsed_ms = max(int((datetime.now(timezone.utc) - self.start_time).total_seconds() * 1000), 0)
        body: dict[str, Any] = {
            "current_iteration": self.iterations_scored,
            "current_metric_calls": self.current_metric_calls,
            "max_metric_calls": self.max_metric_calls,
            "elapsed_ms": elapsed_ms,
            "minibatch_index": self.minibatch_index or 0,
            "candidates_accepted": self.candidates_accepted,
            "candidates_rejected": self.candidates_rejected,
            "merges_accepted": self.merges_accepted,
            "merges_rejected": self.merges_rejected,
            "eta_seconds": self._eta_seconds(),
        }
        if self.best_score is not None:
            body["best_score"] = self.best_score
        with self._pending_lock:
            wire = {n: dict(p) for n, p in self._pending_points.items()}
            for n, proposal in self._pending_proposals.items():
                point = wire.get(n, dict(proposal["point"]))
                point["parent_instructions"] = proposal["parent_instructions"]
                point["proposed_instructions"] = proposal["proposed_instructions"]
                point["components_updated"] = proposal["components_updated"]
                wire[n] = point
            candidates = [dict(self._pending_candidates[i]) for i in sorted(self._pending_candidates)]
        body["iteration_points"] = [wire[n] for n in sorted(wire)]
        if candidates:
            body["candidates"] = candidates
        return body

    def mark_progress_delivered(self, progress: dict[str, Any]) -> None:
        """Prune what a delivered patch carried, only in the version it carried.

        Called by the exporter on a 2xx only. A failed patch leaves everything pending,
        so the next patch carries it again. A point, proposal or candidate that changed
        since the patch was built stays pending in its newer version.
        """
        with self._pending_lock:
            for sent in progress.get("iteration_points") or []:
                n = int(sent["iteration_number"])
                base = {k: v for k, v in sent.items() if k not in _PROPOSAL_KEYS}
                if self._pending_points.get(n) == base:
                    del self._pending_points[n]
                proposal = self._pending_proposals.get(n)
                if (
                    proposal is not None
                    and "proposed_instructions" in sent
                    and all(sent.get(k) == proposal[k] for k in _PROPOSAL_KEYS)
                ):
                    del self._pending_proposals[n]
            for sent in progress.get("candidates") or []:
                idx = int(sent["candidate_idx"])
                if self._pending_candidates.get(idx) == sent:
                    del self._pending_candidates[idx]

    def finalize(self) -> None:
        """Finalize and export the optimization run."""
        with self._update_lock:
            if self._finalized:
                return
            self._finalized = True

        self.status = "completed"
        # Clear any reason a reversible failure reported earlier in this process. The
        # completing record carries `status` and `error_message` together, so a run that
        # outlived a reported interruption would otherwise land as `completed` still
        # wearing the exception — rendering a successful run as an error.
        self.error_message = None
        self.end_time = datetime.now(timezone.utc)

        duration_s = (self.end_time - self.start_time).total_seconds()
        logger.info(
            f"Optimization completed in {duration_s:.1f}s: "
            f"{len(self.iterations)} iterations, {len(self.candidates)} candidates, "
            f"best_score={self.best_score}"
        )

        # Export via cmpnd exporter: create, update, or skip — see _flush_terminal.
        # Best-effort for the same reason finalize_error's flush is: the caller is
        # holding a compiled program that cost real money to produce, and an
        # unreachable backend must not be what takes it away from them. Every arm
        # writes over the network before returning, so any of them can raise.
        try:
            self._flush_terminal()
        except Exception:
            logger.exception("Failed to export terminal optimization run")

    def _flush_terminal(self) -> None:
        """Send the terminal run to the backend.

        - never started (no start() call): the run has no id yet, so get one and
          write the whole finished record to it (_export).
        - started with an id: update the existing record (_export_update).
        - started but WITHOUT an id: start()'s synchronous create raised
          (export_optimization_start returns a real id or raises — it never
          returns an empty one), so no server run exists to transition and
          there is no id to address. Skip rather than address a missing
          ("None") id — the optimizer exception already propagated.
        """
        if not self._started:
            self._export()
            return
        if not self.optimization_run_id:
            logger.error("optimization run has no id (start export failed); no terminal run written")
            return
        self._close_record()
        self._export_update()

    def _close_record(self) -> None:
        """Stream every row not yet streamed and wait until serve holds them, before a settle.

        The settle states how many rows serve holds, and serve refuses one that states
        more. The stream gives up on a serve that stays unreachable past the transport's
        retry budget, and the settle then states the rows serve acknowledged. A serve
        that has no record route takes the rows in the settle instead.
        """
        if self._record is None:
            return
        self._stream_rows()
        self._record.flush(None)
        # The settle reads the stream's counts, which stay; the sender thread goes.
        self._record.close(timeout=_RECORD_CLOSE_SECONDS)
        if self._record.unsupported:
            logger.warning("cmpnd: serve takes no streamed record rows; the settle carries them")
            self._record = None

    def _resolve_generated_program(self, exp: Any) -> None:
        """Give a run that names no program the id of its generated name, before it is sent.

        Resolved now, on the caller's thread, because the run's first record goes out
        synchronously and must carry its program id. The exporter keeps the answer for
        the process, so the run's rollouts, whose traces carry the same name, cost no
        second request. A name serve refuses or cannot answer leaves the run without an
        id.
        """
        if self.program_id is None and self.generated_program_name is not None:
            self.program_id = program_naming.resolve_generated_name(exp, self.generated_program_name)

    def _publish_program(self) -> None:
        """Let the traces this run emits find its program by its run id.

        A trace with no program of its own, such as a reflection or judge call, or a
        judge module's trace, takes the run's program (`context.optimization_program_id`).
        The id is the one this run resolved, so publishing it costs no request.
        """
        if self.optimization_run_id and self.program_id is not None:
            context.set_optimization_program_id(self.optimization_run_id, self.program_id)

    def _export_update(self) -> None:
        """Write the closing record of a run serve already holds. Blocking, never raises.

        A run whose closing record does not land reads ``running`` on serve, so a
        failure names the run.
        """
        exp = self._active_exporter()
        if not exp:
            logger.warning("No exporter available, optimization run not updated")
            return
        try:
            exp.export_optimization_complete(self)
        except Exception as e:
            logger.error(
                "cmpnd: optimization run %s was not closed on cmpnd; it will show running (%s)",
                self.optimization_run_id,
                e,
            )
            return
        logger.debug(f"Updated optimization run {self.optimization_run_id}")

    def _export(self) -> None:
        """Write a run that was never start()ed, in one go at the end.

        It goes through the same call start() uses, and that is not a shortcut:
        creation is reserve-then-PUT, and neither half assumes anything about
        what state the run is in. Reserve names the run; the PUT says what it is
        — `running` when start() makes the call, finished when this one does.

        A run that skips start() therefore needs no path of its own: there is
        no id for this call to invent, and no sentinel standing in for one.
        """
        exp = self._active_exporter()
        if not exp:
            logger.warning("No exporter available, optimization run not exported")
            return
        self._resolve_generated_program(exp)
        # Guarded exactly as start() guards it: the exporters that never reach
        # serve return None here, so an unconditional assignment would write None
        # over a real id the moment one of them meets a run that already has one.
        assigned = exp.export_optimization_start(self)
        if assigned:
            self.optimization_run_id = assigned
        logger.debug(f"Exported optimization run {self.optimization_run_id}")

    def to_api_dict(self, *, include_datasets: bool = True) -> dict[str, Any]:
        """Convert to API-compatible dictionary.

        All values are sanitized to ensure JSON serializability. ``include_datasets=False``
        leaves out the datasets, and keeps the run's hashes of their examples.
        """
        data = {
            "optimization_run_id": str(self.optimization_run_id),
            "optimizer_type": self.optimizer_type,
            "program_name": self.program_name,
            "config": _sanitize_for_json(self.config),
            "model_name": self.model_name,
            "reflection_model_name": self.reflection_model_name,
            "valset_hash": self.valset_hash,
            "component_signature_hash": self.component_signature_hash,
            "start_time": stamp(self.start_time) if self.start_time else None,
            "end_time": stamp(self.end_time) if self.end_time else None,
            "status": self.status,
            "error_message": self.error_message,
            "total_iterations": len(self.iterations),
            "total_candidates": len(self.candidates),
            "total_metric_calls": int(self.total_metric_calls) if self.total_metric_calls else 0,
            "best_candidate_idx": int(self.best_candidate_idx) if self.best_candidate_idx is not None else None,
            "best_score": finite(self.best_score),
            "pareto_frontier": [int(x) for x in self.pareto_frontier] if self.pareto_frontier else [],
            "max_metric_calls": int(self.max_metric_calls) if self.max_metric_calls else 0,
            "current_metric_calls": int(self.current_metric_calls) if self.current_metric_calls else 0,
            "candidates": [c.to_api_dict() for c in self.candidates],
            "compiled_program_state": _sanitize_for_json(self.compiled_program_state),
            "compiled_from_run_id": self.compiled_from_run_id,
            "metric_name": self.metric_name,
            "metric_hash": self.metric_hash,
            "project": self.project_tags[0] if self.project_tags else None,
            "project_tags": self.project_tags if self.project_tags else [],
        }

        if self.decision_evidence is not None:
            data["decision_evidence"] = _sanitize_for_json(self.decision_evidence)

        if self.end_time is not None:
            data["duration_ms"] = int((self.end_time - self.start_time).total_seconds() * 1000)

        # A streamed record's rows are on serve already, and the record states how many,
        # and which attempt wrote them. Otherwise the rows travel here.
        if self._record is not None:
            data["record_rows"] = self._record.next_sequence()
            data["record_attempt"] = self._record.attempt
        else:
            data["iterations"] = [it.to_api_dict() for it in self.iterations]

        # Include dataset_hash (combined) in the run data
        data["dataset_hash"] = self.dataset_hash
        if self.trainset_size is not None:
            data["trainset_size"] = self.trainset_size
        if self.valset_size is not None:
            data["valset_size"] = self.valset_size

        if self.program_id is not None:
            data["program_id"] = self.program_id

        # Only when there is code to name: an absent entry already means "instruction" to
        # serve, and an absent key leaves whatever the row holds alone.
        if self.component_types:
            data["component_types"] = dict(self.component_types)

        # Build datasets array
        datasets = []
        trainset = self._trainset or []
        valset = self._valset or []
        has_train = bool(trainset)
        has_val = bool(valset)

        if (has_train or has_val) and include_datasets:
            from .. import dataset_sync

            same_split = self.trainset_hash and self.trainset_hash == self.valset_individual_hash

            if same_split and has_train:
                # train == val: one dataset with role "trainval"
                try:
                    exists = dataset_sync.check_dataset_exists(self.trainset_hash)
                except Exception:
                    exists = False
                datasets.append(
                    dataset_sync.build_dataset_payload(
                        devset=trainset,
                        dataset_hash=self.trainset_hash,
                        include_examples=not exists,
                        role="trainval",
                    )
                )
            else:
                if has_train and self.trainset_hash:
                    try:
                        exists = dataset_sync.check_dataset_exists(self.trainset_hash)
                    except Exception:
                        exists = False
                    datasets.append(
                        dataset_sync.build_dataset_payload(
                            devset=trainset,
                            dataset_hash=self.trainset_hash,
                            include_examples=not exists,
                            role="train",
                        )
                    )
                if has_val and self.valset_individual_hash:
                    try:
                        exists = dataset_sync.check_dataset_exists(self.valset_individual_hash)
                    except Exception:
                        exists = False
                    datasets.append(
                        dataset_sync.build_dataset_payload(
                            devset=valset,
                            dataset_hash=self.valset_individual_hash,
                            include_examples=not exists,
                            role="val",
                        )
                    )

        if has_train or has_val:
            # Per-run split membership
            def _example_input_hash(ex):
                inputs, _ = helpers.split_example(ex)
                return identity.compute_example_hash(inputs) if inputs else ""

            data["train_example_hashes"] = [_example_input_hash(ex) for ex in trainset]
            data["val_example_hashes"] = [_example_input_hash(ex) for ex in valset]
            # Validation-set identity for run comparability: a hash of
            # the sorted val input-hash list. Stable across trainset changes,
            # order-independent, and re-derivable by serve from the same column.
            data["valset_identity_hash"] = identity.compute_valset_identity_hash(data["val_example_hashes"])

        if datasets:
            data["datasets"] = datasets

        # Verify the data is JSON-serializable before returning
        try:
            json.dumps(data)
        except (TypeError, ValueError) as e:
            logger.error(f"Data serialization check failed: {e}")
            # Log which field is problematic
            for key, value in data.items():
                try:
                    json.dumps({key: value})
                except (TypeError, ValueError):
                    logger.error(f"  Problematic field: {key}")

        return data


class _OpenRunRecord:
    """An open run as ``send_record_update`` writes it: no datasets, and no statement of its rows."""

    def __init__(self, trk: OptimizationTracker) -> None:
        self._tracker = trk

    @property
    def optimizer_type(self) -> str | None:
        return self._tracker.optimizer_type

    @property
    def optimization_run_id(self) -> str | None:
        return self._tracker.optimization_run_id

    def to_api_dict(self) -> dict[str, Any]:
        data = self._tracker.to_api_dict(include_datasets=False)
        # A record that states its row count settles the run's rows.
        for name in ("record_rows", "record_attempt", "iterations"):
            data.pop(name, None)
        return data

    def to_progress_dict(self) -> dict[str, Any]:
        return self._tracker.to_progress_dict()

    def mark_progress_delivered(self, progress: dict[str, Any]) -> None:
        self._tracker.mark_progress_delivered(progress)


def active_cmpnd_callback() -> Any:
    """The CmpndCallback in ``dspy.settings.callbacks``, or None."""
    try:
        import dspy

        for cb in getattr(dspy.settings, "callbacks", []):
            if hasattr(cb, "_active_optimization_run_id"):
                return cb
    except Exception:
        pass
    return None


def start_trace_attribution(
    trk: OptimizationTracker, describe_trace: context.TraceDescriber | None = None
) -> Callable[[], None]:
    """Start ``trk``'s run and give every trace from here on its id; return the cleanup.

    Shared by every optimizer the SDK records. The run starts first, so the id each
    trace carries is the one serve assigned. The id goes on the CmpndCallback as well
    as the context, because evaluator threads need not inherit context variables.
    ``describe_trace`` gives each of the run's traces its phase, labels and program as it starts
    (`context.set_trace_describer`).
    """
    cmpnd_cb = active_cmpnd_callback()
    prior_callback_run_id = cmpnd_cb._active_optimization_run_id if cmpnd_cb is not None else None
    prior_context_run_id = context.get_current_optimization_run_id()
    trk.start()
    if describe_trace is not None and trk.optimization_run_id is not None:
        context.set_trace_describer(trk.optimization_run_id, describe_trace)
    context.set_current_optimization_run_id(trk.optimization_run_id)
    if cmpnd_cb is not None:
        cmpnd_cb._active_optimization_run_id = trk.optimization_run_id

    def restore() -> None:
        if trk.optimization_run_id is not None:
            context.set_trace_describer(trk.optimization_run_id, None)
        if cmpnd_cb is not None:
            cmpnd_cb._clear_optimization_trace_state()
            cmpnd_cb._active_optimization_run_id = prior_callback_run_id
        context.set_current_optimization_run_id(prior_context_run_id)

    return restore


def estimate_max_metric_calls(
    *,
    student: Any,
    trainset: list[Any],
    valset: list[Any] | None,
    max_metric_calls: int | None = None,
    max_full_evals: int | None = None,
    auto: str | None = None,
) -> int:
    """Estimate GEPA's total metric-call budget up front.

    The initial "running" record needs a non-zero budget so the progress bar and
    ETA have a denominator; for an ``auto="light|medium|heavy"`` preset GEPA only
    settles ``max_metric_calls`` once the first budget event fires, which showed
    the run at 0-of-0 until then. This is the single source of the estimate,
    shared by the ``_gepa_patch`` monkeypatch and the deprecated ``TrackedGEPA``
    (``tests/test_tracked_gepa.py`` is the oracle that pins the two together).

    Precedence: an explicit ``max_metric_calls`` wins; then ``max_full_evals``
    × dataset size; then GEPA's auto-budget formula (approximate); else 0.
    """
    if max_metric_calls:
        return max_metric_calls

    effective_valset = valset if valset is not None else trainset
    valset_size = len(effective_valset)
    trainset_size = len(trainset)

    if max_full_evals:
        # Rough estimate: full evals + trainset bootstrap + minibatch evals.
        return max_full_evals * (valset_size + trainset_size)

    if auto:
        # Approximate GEPA's auto_budget formula.
        num_candidates = {"light": 6, "medium": 12, "heavy": 18}.get(auto, 6)
        num_preds = 1
        if hasattr(student, "named_predictors"):
            num_preds = max(1, len(list(student.named_predictors())))

        minibatch_size = 35  # GEPA default
        num_trials = int(max(2 * (num_preds * 2) * math.log2(num_candidates), 1.5 * num_candidates))

        budget = valset_size + num_candidates * 5 + num_trials * minibatch_size
        budget += (num_trials // 5 + 1) * valset_size  # Full eval every ~5 iterations
        return budget

    return 0


# The kind serve's display reads as "render as Python, diff by line" — the same word the
# hosted optimizer records (`optimizer/internal/runreport`).
COMPONENT_KIND_CODE = "code"


def code_component_types(student: Any) -> dict[str, str]:
    """Name each `dspy.Flex` in a program as a CODE component, keyed by its parameter path.

    The parameter path is the key dspy's GEPA gives a Flex's candidate
    (`enumerate_flex_submodules`), so this map and the run's candidates agree on names.
    serve cannot tell source from prose on its own, and without this a Flex's module
    source renders as a word-diffed paragraph.

    Empty for a program with no Flex, and for anything that is not a dspy module.
    """
    import dspy

    if not isinstance(student, dspy.Module):
        return {}
    return {name: COMPONENT_KIND_CODE for name, sub in student.named_parameters() if isinstance(sub, dspy.Flex)}


def enrich_from_program(
    trk: OptimizationTracker,
    *,
    student: Any,
    trainset: list[Any],
    valset: list[Any] | None = None,
    lm: Any | None = None,
    reflection_lm: Any | None = None,
    config: dict[str, Any] | None = None,
    metric_fn: Any | None = None,
    max_metric_calls: int | None = None,
) -> None:
    """Populate an OptimizationTracker's identity/dataset/config fields from a
    live program, ready for ``start()``.

    Single source of truth for the deploy-driven GEPA path and the
    in-process ``dspy.GEPA.compile`` monkeypatch (``_gepa_patch``) — both call
    this so the emitted ``optimization_run`` payload shape can't drift between
    the push and the in-band paths. Sets program/dataset hashes, the datasets the
    finalize payload builds from, model/metric identity, and config; does NOT
    call ``start()`` or touch the optimization context (those are the caller's
    orchestration). Idempotent field assignment.
    """
    trk.program_name = student.__class__.__name__

    # Continuation: an already-optimized student carries its prior run id.
    prev_run_id = getattr(student, "_optimization_run_id", None)
    if prev_run_id is not None:
        trk.compiled_from_run_id = str(prev_run_id)

    effective_valset = valset if valset is not None else trainset

    # Datasets the finalize() payload builds from.
    trk._trainset = list(trainset)
    trk._valset = list(effective_valset)

    # Individual hashes (dataset dedup) + combined hash (run grouping).
    trk.trainset_hash = OptimizationTracker.compute_valset_hash(trainset)
    trk.valset_individual_hash = OptimizationTracker.compute_valset_hash(effective_valset)
    if valset is not None:
        trk.dataset_hash = OptimizationTracker.compute_valset_hash(list(trainset) + list(valset))
    else:
        trk.dataset_hash = trk.trainset_hash
    trk.valset_hash = trk.dataset_hash  # backward compat

    # Component signature hash from the student's predictors.
    components: list[dict[str, Any]] = []
    if hasattr(student, "named_predictors"):
        for name, pred in student.named_predictors():
            comp: dict[str, Any] = {"name": name}
            sig = getattr(pred, "signature", None)
            if sig is not None:
                if hasattr(sig, "input_fields"):
                    comp["inputs"] = list(sig.input_fields.keys())
                if hasattr(sig, "output_fields"):
                    comp["outputs"] = list(sig.output_fields.keys())
            components.append(comp)
    trk.component_signature_hash = identity.compute_signature_hash(components)
    trk.component_types = code_component_types(student)

    # Model names.
    if lm is not None and getattr(lm, "model", None):
        trk.model_name = lm.model or ""
    if reflection_lm is not None and getattr(reflection_lm, "model", None):
        trk.reflection_model_name = reflection_lm.model or ""

    # Config (carry the caller's keys, attach the components list).
    cfg = dict(config or {})
    for model, config_key in ((lm, "model_reasoning_effort"), (reflection_lm, "reflection_sampling")):
        effort = getattr(model, "kwargs", {}).get("reasoning_effort") if model is not None else None
        if isinstance(effort, str) and effort.strip():
            if config_key == "reflection_sampling":
                cfg[config_key] = {**cfg.get(config_key, {}), "reasoning_effort": effort}
            else:
                cfg[config_key] = effort
    if components:
        cfg["components"] = components
    trk.config = cfg

    # Metric identity.
    if metric_fn is not None and callable(metric_fn):
        trk.metric_hash = identity.compute_metric_hash(metric_fn)
        trk.metric_name = getattr(metric_fn, "__name__", None) or str(metric_fn)

    if max_metric_calls is not None:
        trk.max_metric_calls = max_metric_calls
