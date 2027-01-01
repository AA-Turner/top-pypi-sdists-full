"""The step runner: what executes one step of a run.

The engine's attempt workflow asks a :class:`StepRunner` to run one leg of a step's attempt and
records whatever it reports. A leg is one function invocation. Most steps fit one: the runner
reports the attempt's outcome, outputs or an error. A step that does not fit ends its leg with
a continuation instead (:attr:`StepOutcome.continuation`), a :class:`Carried` envelope the
engine hands the attempt's next leg (:attr:`StepRequest.carried`) and never reads, so the
attempt goes on in a new invocation; the request's :class:`LegBudget` says when a leg should
stop starting work and stop waiting. A continuation may come with a delay
(:attr:`StepOutcome.after_seconds`): the engine starts the next leg no sooner than that, and
runs nothing for the attempt meanwhile. See ``docs/pipeline-engine-continuation-spec.md``.

:class:`UnavailableRunner` fails every step without retry, for an engine that cannot execute
declarations.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from typing import Protocol

from segmentstream.engine.core import CheckResult, Graph, Output, PlanStep, Selection
from segmentstream.warehouse._errors import TransientWarehouseError
from segmentstream.warehouse._leg import LegBudget, LegEnded
from segmentstream.warehouse._publication import PublicationRefused


class AttemptSuperseded(PublicationRefused):
    """The run no longer expects this attempt: the runner stops before writing anything."""


class PublicationUnavailable(TransientWarehouseError):
    """The fence around a commit could not be entered, kept or left.

    No seat of the target table's publication pool came free in time, or the ledger behind the
    fence was unreachable. It is the warehouse's kind of transient failure, so the warehouse
    lets it through unwrapped and the attempt fails retryably; whatever the attempt committed
    before it, a retry commits again.
    """


class Publication(Protocol):
    """What the publish fence yields: the attempt's commit jobs, and the older ones to wait for.

    A warehouse whose commits run as jobs that outlive their worker (BigQuery) waits until
    every job in ``prior`` has ended, then submits each mutation under :meth:`next_id` and
    reports it :meth:`ended` once that is known; one that commits in-process ignores it.
    """

    @property
    def prior(self) -> tuple[tuple[str, str], ...]:
        """``(job id, location)`` of the jobs the step's earlier attempts registered."""
        ...

    async def next_id(self, location: str) -> str:
        """The id of this attempt's next commit job in ``location``, registered first.

        Registration goes through the fence's own lock and checks afresh under it that the run
        still expects this attempt; when it does not, or the lock is gone, this raises and the
        warehouse submits nothing.
        """
        ...

    def ended(self, job_id: str) -> None:
        """The commit job under ``job_id``, an id :meth:`next_id` gave, is known to run no more.

        It finished, successfully or not, or the warehouse refused its submission. Until every
        id it gave is reported so, leaving the fence keeps the attempt's publication seat until
        its lease expires: a commit job whose end is unknown may still be running.
        """
        ...


@dataclass(frozen=True)
class Carried:
    """What one leg of an attempt hands the attempt's next leg: an envelope the engine owns.

    ``author`` is the author's continuation, the value its function asked to go on from;
    ``engine`` is the runner's own state beside it (running totals, scopes, a replayed step's
    journal). Each is a JSON value, or None when absent. Orchestration carries both and reads
    neither: it only checks that each survives a JSON round trip unchanged and stays within its
    bound (:data:`~segmentstream.engine.limits.MAX_CONTINUATION_BYTES`,
    :data:`~segmentstream.engine.limits.MAX_ENGINE_STATE_BYTES`). An envelope belongs to its
    attempt: it goes to the attempt's next leg, never to another attempt, so a retry starts
    with nothing carried.
    """

    author: object | None = None
    engine: object | None = None

    def to_dict(self) -> dict[str, object]:
        """The envelope as the attempt workflow stores it: only the parts that are present."""
        envelope: dict[str, object] = {}
        if self.author is not None:
            envelope["author"] = self.author
        if self.engine is not None:
            envelope["engine"] = self.engine
        return envelope

    @classmethod
    def from_dict(cls, envelope: Mapping[str, object]) -> Carried:
        return cls(envelope.get("author"), envelope.get("engine"))


def encoded_json(value: object) -> bytes:
    """``value`` as compact UTF-8 JSON, the encoding a continuation's bound is measured in.

    Raises :class:`ValueError` when ``value`` is not JSON or does not survive a JSON round trip
    unchanged (a tuple, a non-string key, a number JSON cannot hold, an object of another type).
    """
    try:
        text = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError, RecursionError) as error:
        raise ValueError(f"not JSON: {error}") from error
    decoded = json.loads(text)
    if decoded != value or not _same_types(decoded, value):
        raise ValueError("it does not survive a JSON round trip unchanged")
    return text.encode()


def _same_types(decoded: object, value: object) -> bool:
    """Whether ``value`` has the plain JSON types ``decoded`` has, all the way down: an enum
    equals its value, and a ``str`` or ``dict`` subclass its plain form, but none of them comes
    back from a round trip as itself."""
    if type(decoded) is not type(value):
        return False
    if isinstance(decoded, list) and isinstance(value, list):
        return all(_same_types(d, v) for d, v in zip(decoded, value, strict=True))
    if isinstance(decoded, dict) and isinstance(value, dict):
        return all(_same_types(decoded[key], value[key]) for key in decoded)
    return True


@dataclass(frozen=True)
class StepRequest:
    run_id: str
    step: PlanStep
    attempt: int
    selection: Selection
    graph: Graph
    #: The job the run was started from, when it was; decides the config an asset receives.
    job: str | None = None
    #: The fence around the attempt's commit into a target table, called with the table's
    #: qualified name: a runner enters it around its final write into the warehouse (a model's
    #: replacement or partition merge, an ingestion's load or merge into its target) once its
    #: work is done, and holds it until the write finishes. Entering first takes a seat in the
    #: table's publication pool, waiting for one while the table has its limit of commits in
    #: flight (raising :class:`PublicationUnavailable` when none comes in time), then the
    #: step's publication lock, and raises :class:`AttemptSuperseded` when the run no longer
    #: expects this attempt, which the runner lets through without writing; held, no other
    #: attempt of the step commits. It yields the attempt's :class:`Publication`, whose job
    #: protocol keeps a commit job that outlives its worker ordered too. So the newest
    #: attempt's commit is always the last.
    #: A leg the budget ends inside the fence (:class:`LegEnded`) leaves the lock but keeps the
    #: attempt's seat, renewed, since its commit job still runs; the next leg's entry renews or
    #: retakes that seat and checks again that the run expects the attempt. Every id
    #: :meth:`Publication.next_id` gave in an earlier leg counts as a job whose end is unknown
    #: until the warehouse asks for it again in this leg and reports it ended.
    publish: Callable[[str], AbstractAsyncContextManager[Publication]] | None = None
    #: Which leg of the attempt this is: 1 for its first, the only one of a step that fits.
    leg: int = 1
    #: What the attempt's previous leg handed this one; None on the attempt's first leg.
    carried: Carried | None = None
    #: When this leg stops starting work and stops waiting, on the worker's own monotonic
    #: clock; None when nothing bounds it, and a wait lasts as long as its job.
    budget: LegBudget | None = None


@dataclass(frozen=True)
class StepOutcome:
    """What one leg of a step reported.

    The attempt's outcome: outputs on success, with a check step's answer in ``check``,
    otherwise an error and whether to retry. Or, with ``continuation`` and no error, no outcome
    yet: the attempt goes on in its next leg from that envelope, and ``outputs`` are ignored. An
    error is a failure whatever else it carries.
    """

    outputs: tuple[Output, ...] = ()
    error: str | None = None
    retryable: bool = True
    #: With a check step's success: the result its check returned, passed or not.
    check: CheckResult | None = None
    #: The attempt goes on in another leg, starting from this envelope.
    continuation: Carried | None = None
    #: With a continuation: the next leg starts no sooner than this many seconds after this one
    #: ends (a row ingestion's call asked for it); None to start it at once. A finite number
    #: over 0 and at most :data:`~segmentstream.engine.limits.MAX_CONTINUE_AFTER_SECONDS`, else
    #: the attempt fails, not retried. It is the engine's, never part of the envelope.
    after_seconds: float | None = None
    #: One line on where the step stands, for the attempt's log tail: the rows staged so far,
    #: or the warehouse job waited on.
    progress: str | None = None

    @property
    def succeeded(self) -> bool:
        return self.error is None and self.continuation is None

    @property
    def continues(self) -> bool:
        """The leg ended and the attempt did not: it goes on from ``continuation``."""
        return self.error is None and self.continuation is not None


class StepRunner(Protocol):
    async def run(self, request: StepRequest) -> StepOutcome:
        """Runs one leg of the request's attempt.

        A runner whose leg ends inside a wait returns a continuation; one that lets
        :class:`LegEnded` escape instead ends the leg with the envelope it was given, so the
        next leg starts from what this one started from. Neither is ever a failure.
        """
        ...


class CancellingRunner(Protocol):
    """A runner that can stop what an attempt left running between two of its legs.

    Optional: orchestration calls :meth:`cancel`, best effort and within the leg's budget, when
    a later leg of a multi-leg attempt finds its run being cancelled, before it fails the
    attempt for good and does no work. A runner without it is fine; what it left running then
    runs to its end, and the attempt's seats wait for their leases.
    """

    async def cancel(self, request: StepRequest) -> None:
        """Cancels what ``request.carried`` says still runs (a warehouse job, say)."""
        ...


class UnavailableRunner:
    """Fails every step, not retryably: the engine cannot execute declarations yet."""

    async def run(self, request: StepRequest) -> StepOutcome:
        return StepOutcome(
            error="The SegmentStream engine cannot execute steps in this release.", retryable=False
        )


__all__ = [
    "AttemptSuperseded",
    "CancellingRunner",
    "Carried",
    "LegBudget",
    "LegEnded",
    "Publication",
    "PublicationUnavailable",
    "StepOutcome",
    "StepRequest",
    "StepRunner",
    "UnavailableRunner",
    "encoded_json",
]
