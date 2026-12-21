"""The comparison of candidate runs against a baseline run, as read by ``client.evaluation.compare()``.

The models mirror the API report (``POST /evaluations_v2/{slug}/runs/compare``). Codes stay plain strings:
the API adds codes over time and an older SDK must still read the report.
"""

from __future__ import annotations

import warnings
from collections.abc import Awaitable, Callable
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr

from mistralai.evaluations._api import ObservabilityAPIError
from mistralai.evaluations.api_models import EvaluationRunRecordResponse, EvaluationRunResponse
from mistralai.evaluations.models import EvaluationRun, Evaluator

# At most this many candidates per comparison, as the API allows.
MAX_COMPARISON_CANDIDATES = 10

GateDecision = Literal["pass", "fail", "inconclusive"]

# The pairs ``records()`` keeps. worse: the evaluator goes from pass to fail or newly errors. better: from fail
# to pass. unchanged: neither. set_aside: the records the report sets aside (not common to both runs).
ComparedRecordsChange = Literal["worse", "better", "unchanged", "set_aside"]

# The statistic id of the "share of records that meet the goal" row.
PASS_STATISTIC = "pass"

_VERDICT_LABELS = {
    "better": "Better",
    "worse": "Worse",
    "changed": "Changed",
    "no_detected_difference": "No detected difference",
    "not_enough_data": "Not enough data",
    "not_tested": "Not tested",
    "not_comparable": "Not comparable",
}
_DECISION_LABELS = {"pass": "Pass", "fail": "Fail", "inconclusive": "Inconclusive"}
_OPERATOR_SIGNS = {"gte": "≥", "lte": "≤"}


class _ComparisonModel(BaseModel):
    # Read-only views of the API report: fields added later by the API are ignored, never rejected.
    model_config = ConfigDict(extra="ignore", frozen=True)


class ComparedRun(_ComparisonModel):
    id: str
    name: str
    status: str
    tags: list[str] = Field(default_factory=list)
    created_at: str | None = None
    record_count: int | None = None
    # Records whose task failed. None when the run does not report it.
    failed_record_count: int | None = None
    num_generations: int = 1


class ComparisonMetricId(_ComparisonModel):
    evaluator: str
    # A statistic id of the evaluator ("avg", "pass_at_3"), or "pass": the share of records that meet the goal.
    statistic: str

    def __str__(self) -> str:
        return f"{self.evaluator} · {self.statistic}"


class ComparisonEvidence(_ComparisonModel):
    method: str | None = None
    pairs: int
    interval: tuple[float, float] | None = None
    p_value: float | None = None
    adjusted_p_value: float | None = None
    reason: str | None = None


class ComparisonFlips(_ComparisonModel):
    pass_to_fail: int
    fail_to_pass: int


class ComparisonExclusions(_ComparisonModel):
    errors: int = 0
    new_errors: int = 0
    unscored: int = 0


class ComparisonGoalRule(_ComparisonModel):
    statistic: str
    operator: str
    value: float | None = None
    min: float | None = None
    max: float | None = None
    min_coverage: float | None = None

    def __str__(self) -> str:
        if self.operator == "between":
            return f"{self.statistic} between {_number(self.min)} and {_number(self.max)}"
        sign = _OPERATOR_SIGNS.get(self.operator, self.operator)
        return f"{self.statistic} {sign} {_number(self.value)}"


class ComparisonGoalSide(_ComparisonModel):
    met: bool | None = None
    rules: list[ComparisonGoalRule] = Field(default_factory=list)


class ComparisonGoal(_ComparisonModel):
    scope: str = "whole_run"
    baseline: ComparisonGoalSide | None = None
    candidate: ComparisonGoalSide | None = None


class ComparisonMetric(_ComparisonModel):
    id: ComparisonMetricId
    # Counts in the CI gate (evaluators with a goal). Other rows still get a verdict, for information.
    counts_in_gate: bool
    direction: str | None = None
    baseline: float | None = None
    candidate: float | None = None
    delta: float | None = None
    verdict: str
    evidence: ComparisonEvidence
    flips: ComparisonFlips | None = None
    excluded: ComparisonExclusions = Field(default_factory=ComparisonExclusions)
    goal: ComparisonGoal | None = None
    message: str


class ComparisonGateReason(_ComparisonModel):
    code: str
    # The metric behind the reason, for metric codes.
    metric_id: ComparisonMetricId | None = None
    message: str


class ComparisonGate(_ComparisonModel):
    decision: GateDecision
    reasons: list[ComparisonGateReason] = Field(default_factory=list)


class ComparabilityCheck(_ComparisonModel):
    code: str
    message: str


class ComparisonRecordCounts(_ComparisonModel):
    matched: int
    content_changed: int = 0
    content_unknown: int = 0
    ambiguous: int = 0
    only_in_baseline: int = 0
    only_in_candidate: int = 0

    @property
    def set_aside(self) -> int:
        """Records of both runs that are never compared: content changed or unknown, or ambiguous pairing."""
        return self.content_changed + self.content_unknown + self.ambiguous


class ComparedCandidate(_ComparisonModel):
    run: ComparedRun
    # One or two sentences: why the gate is inconclusive if it is, what is better or worse, what changed
    # outside the gate.
    summary: str
    gate: ComparisonGate
    comparability: list[ComparabilityCheck] = Field(default_factory=list)
    records: ComparisonRecordCounts
    metrics: list[ComparisonMetric] = Field(default_factory=list)


class ComparisonGateError(Exception):
    """A candidate did not pass the comparison gate. ``candidate`` is the first one that did not."""

    def __init__(self, message: str, *, candidate: ComparedCandidate, baseline: ComparedRun) -> None:
        super().__init__(message)
        self.candidate = candidate
        self.baseline = baseline
        self.decision: GateDecision = candidate.gate.decision
        self.reasons: list[ComparisonGateReason] = list(candidate.gate.reasons)


class ComparisonGateFailedError(ComparisonGateError):
    """A candidate is worse than the baseline on a metric of the gate, or cannot be compared on one."""


class ComparisonGateInconclusiveError(ComparisonGateError):
    """Nothing in the gate could be tested for a candidate (too few records, a run in error or still running)."""


class EvaluationRunNotInEvaluationError(ObservabilityAPIError):
    """A compared run is not in the baseline's evaluation, or is not visible to this API key."""


class ComparisonWorkLimitExceededError(ObservabilityAPIError):
    """The record pairs of older runs hold too many scores to read in one request; run the evaluation again."""


class ComparedRecordSide(_ComparisonModel):
    """One side of an evaluator on a pair: its per-record values, and whether it meets the goal."""

    # Statistic id -> this record's value over its successful scores ("avg", "pass_at_3").
    values: dict[str, float] = Field(default_factory=dict)
    # None without a goal or without a successful score.
    passed: bool | None = None
    # No successful score because the task or the scorer failed.
    errored: bool = False


class ComparedRecordEvaluator(_ComparisonModel):
    """What one evaluator says about a pair. ``baseline`` or ``candidate`` is None when that side has no record."""

    evaluator: str
    baseline: ComparedRecordSide | None = None
    candidate: ComparedRecordSide | None = None
    # Statistic id -> candidate minus baseline, on common records.
    deltas: dict[str, float] = Field(default_factory=dict)
    # "pass_to_fail", "fail_to_pass", "both_pass", "both_fail", "new_error", "error_fixed" or "both_error". Only on
    # common records, and flips only when both runs have the same goal.
    transition: str | None = None


class ComparedRecordPair(_ComparisonModel):
    """A record of the baseline and the same record in the candidate, matched by dataset record or by input."""

    # "matched" for a common record; otherwise why the report sets it aside ("only_in_candidate", ...).
    state: str
    dataset_record_id: str | None = None
    # The full records: input, output, every score with its rationale. None on the side the record is missing from.
    baseline: EvaluationRunRecordResponse | None = None
    candidate: EvaluationRunRecordResponse | None = None
    evaluators: list[ComparedRecordEvaluator] = Field(default_factory=list)

    def evaluator(self, name: str) -> ComparedRecordEvaluator:
        """The entry of the evaluator named ``name``."""
        for evaluator in self.evaluators:
            if evaluator.evaluator == name:
                return evaluator
        msg = f"this pair has no evaluator named '{name}'"
        raise KeyError(msg)


class ComparedRecordsChangeCounts(_ComparisonModel):
    """How many pairs fall in each change. Without an evaluator, a common record can be both worse and better."""

    all: int
    worse: int
    better: int
    unchanged: int
    set_aside: int


class ComparedRecords(_ComparisonModel):
    """The record pairs of a candidate and the baseline, as returned by :meth:`ComparisonReport.records`."""

    baseline: ComparedRun
    candidate: ComparedRun
    # Counts over every pair, whatever ``change`` and ``limit`` kept.
    change_counts: ComparedRecordsChangeCounts
    pairs: list[ComparedRecordPair] = Field(default_factory=list)

    def to_pandas(self) -> Any:
        """The pairs as a pandas ``DataFrame``, one row per pair. Needs pandas installed.

        Columns: ``state``, ``dataset_record_id``, then per evaluator ``<name>.transition``, ``<name>.baseline``,
        ``<name>.candidate`` and ``<name>.delta`` (the per-record ``avg``).
        """
        try:
            import pandas as pd  # type: ignore[import-untyped,import-not-found,unused-ignore]
        except ImportError as error:
            msg = "to_pandas() needs pandas: pip install pandas"
            raise ImportError(msg) from error
        return pd.DataFrame([_pair_row(pair) for pair in self.pairs])


def _pair_row(pair: ComparedRecordPair) -> dict[str, object]:
    row: dict[str, object] = {"state": pair.state, "dataset_record_id": pair.dataset_record_id}
    for entry in pair.evaluators:
        row[f"{entry.evaluator}.transition"] = entry.transition
        row[f"{entry.evaluator}.baseline"] = entry.baseline.values.get("avg") if entry.baseline else None
        row[f"{entry.evaluator}.candidate"] = entry.candidate.values.get("avg") if entry.candidate else None
        row[f"{entry.evaluator}.delta"] = entry.deltas.get("avg")
    return row


# Reads the pairs of one candidate: (candidate_id, change, evaluator, order_by, limit). Set by compare().
RecordsReader = Callable[
    [str, ComparedRecordsChange | None, str | None, str | None, int | None], Awaitable[ComparedRecords]
]
CompareRunInput = str | EvaluationRun | EvaluationRunResponse


class ComparisonReport(_ComparisonModel):
    """Candidate runs compared to a baseline run of the same evaluation.

    ``candidates`` keep the order of the ``compare()`` call. ``url`` opens the comparison in AI Studio, when the
    console URL is known.
    """

    baseline: ComparedRun
    candidates: list[ComparedCandidate]
    url: str | None = None
    _records_reader: RecordsReader | None = PrivateAttr(default=None)

    @property
    def decision(self) -> GateDecision:
        """The worst gate decision of the candidates: ``fail``, else ``inconclusive``, else ``pass``.

        The raw decision: ``allow_inconclusive`` only changes what :meth:`raise_for_gate` does with it.
        """
        decisions = {candidate.gate.decision for candidate in self.candidates}
        if "fail" in decisions:
            return "fail"
        if "inconclusive" in decisions:
            return "inconclusive"
        return "pass"

    def candidate(self, run_id: str) -> ComparedCandidate:
        """The candidate whose run id is ``run_id``."""
        for candidate in self.candidates:
            if candidate.run.id == run_id:
                return candidate
        msg = f"run '{run_id}' is not a candidate of this comparison"
        raise KeyError(msg)

    async def records(
        self,
        candidate: ComparedCandidate | CompareRunInput,
        *,
        change: ComparedRecordsChange | None = None,
        evaluator: Evaluator | str | None = None,
        order_by: Evaluator | str | None = None,
        limit: int | None = None,
    ) -> ComparedRecords:
        """The record pairs behind a candidate's verdicts: each record of the baseline next to the candidate's.

        ``change`` keeps the pairs that got ``"worse"`` (pass to fail, or a new error), ``"better"``,
        ``"unchanged"`` or ``"set_aside"``; ``evaluator`` (an ``Evaluator`` or its name) is the one it looks at,
        every evaluator when None. ``order_by`` (an ``Evaluator`` or its name) puts the biggest drop of its score
        first. ``limit`` caps the number of pairs; None reads them all.
        """
        if limit is not None and limit < 1:
            msg = "records() limit must be at least 1"
            raise ValueError(msg)
        candidate_id = _candidate_id(candidate)
        self.candidate(candidate_id)
        if self._records_reader is None:
            msg = "records() needs a report returned by client.evaluation.compare()"
            raise RuntimeError(msg)
        return await self._records_reader(
            candidate_id, change, _evaluator_name(evaluator), _evaluator_name(order_by), limit
        )

    def raise_for_gate(self, *, allow_inconclusive: bool = False) -> None:
        """Raise when a candidate does not pass the gate, for a CI check.

        A ``fail`` raises :class:`ComparisonGateFailedError`. An ``inconclusive`` raises
        :class:`ComparisonGateInconclusiveError`, or only warns with ``allow_inconclusive=True``. A fail wins over
        an inconclusive. The exception carries the candidate and its ``reasons`` (``code``, ``metric_id``,
        ``message``).
        """
        failed = [c for c in self.candidates if c.gate.decision == "fail"]
        if failed:
            raise ComparisonGateFailedError(
                _gate_message(failed, "failed"), candidate=failed[0], baseline=self.baseline
            )
        inconclusive = [c for c in self.candidates if c.gate.decision == "inconclusive"]
        if not inconclusive:
            return
        message = _gate_message(inconclusive, "is inconclusive")
        if allow_inconclusive:
            warnings.warn(message, stacklevel=2)
            return
        raise ComparisonGateInconclusiveError(message, candidate=inconclusive[0], baseline=self.baseline)

    def to_markdown(self) -> str:
        """The report as Markdown, ready to paste in a pull request or a message: one section per candidate."""
        from mistralai.evaluations._comparison_markdown import report_to_markdown

        return report_to_markdown(self)


def _candidate_id(candidate: ComparedCandidate | CompareRunInput) -> str:
    if isinstance(candidate, str):
        return candidate
    if isinstance(candidate, ComparedCandidate):
        return candidate.run.id
    if isinstance(candidate, EvaluationRunResponse):
        return candidate.id
    if candidate.run_id is None:
        msg = "This EvaluationRun was not uploaded (no run_id): it is not a candidate of this comparison"
        raise ValueError(msg)
    return candidate.run_id


def _evaluator_name(evaluator: Evaluator | str | None) -> str | None:
    if evaluator is None or isinstance(evaluator, str):
        return evaluator
    return evaluator.name


def verdict_label(verdict: str) -> str:
    """The word AI Studio shows for a verdict code; an unknown code is shown as is."""
    return _VERDICT_LABELS.get(verdict, verdict.replace("_", " ").capitalize())


def decision_label(decision: str) -> str:
    return _DECISION_LABELS.get(decision, decision.capitalize())


def _gate_message(candidates: list[ComparedCandidate], outcome: str) -> str:
    lines = []
    for candidate in candidates:
        lines.append(f"{candidate.run.name} {outcome}: {candidate.summary}")
        lines += [f"- {reason.message}" for reason in candidate.gate.reasons]
    return "\n".join(lines)


def _number(value: float | None) -> str:
    if value is None:
        return "–"
    return f"{value:.4g}"
