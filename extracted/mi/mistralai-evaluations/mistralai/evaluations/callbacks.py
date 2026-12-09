"""Callbacks: run your own code at each moment of ``evaluation.run()`` and ``evaluation.optimize()``.

Extend :class:`EvaluationCallback`, override the moments you need, and pass an instance (or a list)
as ``callbacks=``::

    class SaveTestRuns(EvaluationCallback):
        async def on_run_end(self, run: RunEnd) -> None:
            if run.trial is not None and run.trial.observation_type == "test":
                save(run.records)

    await client.evaluation.optimize(..., callbacks=[SaveTestRuns()])

Callbacks observe, they never steer: their return value is ignored, and an error they raise is
logged as a warning while the run or the search goes on.
"""

from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import structlog

if TYPE_CHECKING:
    from mistralai.evaluations.models import EvaluationRun, EvaluationRunRecord, Score
    from mistralai.evaluations.optimization.result import OptimizeResult
    from mistralai.evaluations.optimization.search_space import Scalar
    from mistralai.evaluations.statistics import EvaluatorStatistics

logger = structlog.get_logger(__name__)

__all__ = [
    "EvaluationCallback",
    "OptimizationStart",
    "RecordResult",
    "RunEnd",
    "RunStart",
    "Trial",
    "TrialInfo",
]


@dataclass(frozen=True)
class TrialInfo:
    """Which candidate of an ``optimize()`` a run scores.

    ``gen`` is the candidate's id, ``parent_id`` the candidate it was derived from (``None`` for the
    baseline), and ``observation_type`` what the optimizer ran it for: ``"all"`` by default, or a label
    such as ``"train"``, ``"val"``, ``"feedback"`` or ``"test"``.
    """

    gen: str
    parent_id: str | None
    observation_type: str


@dataclass(frozen=True)
class RunStart:
    """A run is about to execute its task. ``run_id`` and ``run_url`` are ``None`` for a local run."""

    name: str | None
    record_count: int
    num_generations: int
    run_id: str | None
    run_url: str | None
    trial: TrialInfo | None
    """``None`` in ``evaluation.run()``; the candidate the run scores in ``optimize()``."""


@dataclass(frozen=True)
class RecordResult:
    """One case is done: the task ran (``record.generations`` holds its outputs) and it is scored.

    ``index`` is the case's position in the run's dataset. Cases finish out of order.
    """

    index: int
    record: EvaluationRunRecord
    run_id: str | None
    trial: TrialInfo | None


@dataclass(frozen=True)
class RunEnd:
    """A run is complete: every case and its scores, in dataset order.

    ``failed_record_count`` counts the cases whose task or a score failed: they are in ``records`` but
    not in ``statistics``. ``run_id`` and ``run_url`` are ``None`` for a local run.
    """

    records: list[EvaluationRunRecord]
    statistics: dict[str, EvaluatorStatistics]
    run_scores: Mapping[str, Score]
    failed_record_count: int
    run_id: str | None
    run_url: str | None
    trial: TrialInfo | None


@dataclass(frozen=True)
class OptimizationStart:
    """An ``optimize()`` is about to search. The id and URL are ``None`` when nothing is saved."""

    algorithm: str
    tunables: tuple[str, ...]
    record_count: int
    steer: str | None
    optimization_id: str | None
    optimization_url: str | None


@dataclass(frozen=True)
class Trial:
    """A new candidate, before its first run: what the optimizer changed and why.

    ``overrides`` holds the tunable values it tries, ``hypothesis`` the optimizer's reason, and
    ``diff`` the code patch from its parent when the optimizer passes one.
    """

    gen: str
    parent_id: str | None
    hypothesis: str | None
    overrides: Mapping[str, Scalar] = field(default_factory=dict)
    diff: str | None = None


class EvaluationCallback:
    """Base class for callbacks: override the moments you need, the others do nothing.

    The same instance works on ``evaluation.run()`` and on ``evaluation.optimize()``, where each
    candidate's run fires the run moments with its ``trial`` filled in.
    """

    async def on_run_start(self, start: RunStart) -> None:
        """A run starts. In ``optimize()``, once for each run of each candidate."""

    async def on_record(self, record: RecordResult) -> None:
        """A case is done and scored. Called concurrently, up to ``max_concurrency`` at a time; a case
        ``optimize()`` runs again after a failure is passed a second time, with its new result."""

    async def on_run_end(self, run: RunEnd) -> None:
        """A run is complete. In ``optimize()``, after its failed cases ran once more."""

    async def on_optimization_start(self, start: OptimizationStart) -> None:
        """``optimize()`` starts its search."""

    async def on_trial(self, trial: Trial) -> None:
        """``optimize()`` evaluates a new candidate for the first time."""

    async def on_optimization_end(self, result: OptimizeResult) -> None:
        """``optimize()`` finished its search; ``result`` is what it returns."""

    async def on_error(self, error: BaseException) -> None:
        """The run or the optimization failed or was interrupted; ``error`` is raised right after."""


type CallbacksInput = EvaluationCallback | Sequence[EvaluationCallback] | None


class _Callbacks:
    """The callbacks passed to one ``run()`` or ``optimize()`` call, each one called in order."""

    def __init__(self, callbacks: Sequence[EvaluationCallback]) -> None:
        self._callbacks = tuple(callbacks)

    @classmethod
    def of(cls, callbacks: CallbacksInput) -> _Callbacks:
        """The callbacks a user passed; none calls nothing."""
        if callbacks is None:
            return cls(())
        items = [callbacks] if isinstance(callbacks, EvaluationCallback) else list(callbacks)
        for item in items:
            if not isinstance(item, EvaluationCallback):
                msg = f"callbacks takes EvaluationCallback instances, got {type(item).__name__}"
                raise TypeError(msg)
        return cls(items)

    def __bool__(self) -> bool:
        return bool(self._callbacks)

    async def emit(self, moment: str, event: Any) -> None:
        for callback in self._callbacks:
            try:
                result = getattr(callback, moment)(event)
                if inspect.isawaitable(result):
                    await result
            except Exception as error:
                logger.warning(
                    "Evaluation callback failed; continuing",
                    callback=type(callback).__name__,
                    moment=moment,
                    error=repr(error),
                    exc_info=True,
                )


@dataclass
class _RunCallbacks:
    """The callbacks of one run. Inside ``optimize()``, the run's end and errors are reported by
    ``optimize()`` itself (``owns_end=False``): the end once the failed cases ran again, and an error
    once for the whole optimization."""

    callbacks: _Callbacks
    trial: TrialInfo | None = None
    owns_end: bool = True

    async def start(self, run: EvaluationRun) -> None:
        await self.callbacks.emit(
            "on_run_start",
            RunStart(
                name=run.name,
                record_count=len(run.dataset),
                num_generations=run.num_generations,
                run_id=run.run_id,
                run_url=run.run_url,
                trial=self.trial,
            ),
        )

    def on_record(self, run: EvaluationRun) -> Callable[[int, EvaluationRunRecord], Awaitable[None]] | None:
        """The per-record hook for ``run``, or ``None`` without callbacks (no extra call per record)."""
        if not self.callbacks:
            return None

        async def _on_record(index: int, record: EvaluationRunRecord) -> None:
            await self.callbacks.emit(
                "on_record", RecordResult(index=index, record=record, run_id=run.run_id, trial=self.trial)
            )

        return _on_record

    async def end(self, run: EvaluationRun) -> None:
        if not self.callbacks:
            return
        await self.callbacks.emit(
            "on_run_end",
            RunEnd(
                records=run.output_records,
                statistics=run.statistics,
                run_scores=run.run_scores,
                failed_record_count=run.failed_record_count,
                run_id=run.run_id,
                run_url=run.run_url,
                trial=self.trial,
            ),
        )

    async def run_ended(self, run: EvaluationRun) -> None:
        if self.owns_end:
            await self.end(run)

    async def run_failed(self, error: BaseException) -> None:
        if self.owns_end:
            await self.callbacks.emit("on_error", error)
