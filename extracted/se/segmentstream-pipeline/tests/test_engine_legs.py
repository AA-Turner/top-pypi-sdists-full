"""Attempts that run as legs, over the in-memory ledger: admission, seats, the fence and bounds.

Each test drives an attempt leg after leg as its attempt workflow does (see :func:`legs`); the
workflow itself runs legs on the Workflow SDK's local world in ``test_engine_service``.
"""

import asyncio
import json
import time
from datetime import timedelta
from types import SimpleNamespace

import pytest
from test_engine_orchestration import (
    DAY,
    TARGET,
    engine,
    graph,
    one_day,
    pooled,
    started,
    step_view,
)

from segmentstream.engine import orchestration
from segmentstream.engine.core import AttemptId, Output, StepFailed, StepStarted, StepSucceeded
from segmentstream.engine.ledger import MemoryLedger
from segmentstream.engine.limits import (
    FUNCTION_MAX_DURATION_SECONDS,
    LEG_BUDGET_SECONDS,
    MAX_CONTINUATION_BYTES,
    MAX_CONTINUE_AFTER_SECONDS,
    MAX_ENGINE_STATE_BYTES,
    MAX_LEGS,
)
from segmentstream.engine.runner import (
    Carried,
    LegEnded,
    PublicationUnavailable,
    StepOutcome,
    StepRequest,
    encoded_json,
)
from segmentstream.engine.runtime import Runtime

POOLED_DAY = "bronze/p@2026-01-01"


@pytest.fixture
def anyio_backend():
    return "asyncio"


class Legs:
    """Continues until its ``legs``-th leg, carrying a cursor and a running total; records every
    request, and moves the runtime's clock by ``seconds`` in each leg."""

    def __init__(self, runtime: Runtime, legs: int = 3, seconds: float = 0.0) -> None:
        self.runtime = runtime
        self.legs = legs
        self.seconds = seconds
        self.requests: list[StepRequest] = []
        self.cancelled: list[StepRequest] = []
        self.last_log = SimpleNamespace(lines=())

    async def run(self, request: StepRequest) -> StepOutcome:
        self.requests.append(request)
        self.runtime.clock.now += timedelta(seconds=self.seconds)
        self.last_log = SimpleNamespace(lines=(f"INFO page {request.leg}",))
        if request.leg < self.legs:
            rows = 10 * request.leg
            return StepOutcome(
                continuation=Carried({"cursor": f"p{request.leg}"}, {"rows": rows}),
                progress=f"{rows} rows\nstaged",
            )
        return StepOutcome((Output(request.step.asset, TARGET, 10 * request.leg),))


async def legs(
    runtime: Runtime, run_id: str, step_id: str = DAY, attempt: int = 1, *, most: int = 10
) -> list[object]:
    """Runs the attempt's legs as its workflow does, each from what the last carried, until one
    does not continue; every leg's report. The envelope goes through JSON, as the Workflow SDK
    keeps a step's result. A leg that asked for a delay is followed by the wait, as in the
    workflow: the runtime's clock moves on by the delay when the attempt still waits."""
    reports: list[object] = []
    carried: Carried | None = None
    for leg in range(1, most + 1):
        report = await orchestration.execute_attempt(
            runtime, run_id, step_id, attempt, leg=leg, carried=carried
        )
        reports.append(report)
        if not isinstance(report, orchestration.Continued):
            break
        stored = json.loads(json.dumps(report.to_dict()))
        carried = Carried.from_dict(stored["continuation"])
        after = stored.get("afterSeconds")
        if after is not None and await orchestration.waits(runtime, run_id, step_id, attempt):
            runtime.clock.now += timedelta(seconds=after)
    return reports


async def launched(runtime: Runtime, **selection) -> str:
    record, _, launch = await started(runtime, **selection)
    await orchestration.advance(runtime, record.id, launcher=launch)
    return record.id


def outcomes(reports: list[object]) -> list[str]:
    return [
        "continued"
        if isinstance(report, orchestration.Continued)
        else getattr(report, "outcome", None) or "nothing"
        for report in reports
    ]


# ---- legs carry the envelope; the run sees one attempt -------------------------------------


@pytest.mark.anyio
async def test_legs_carry_the_envelope_and_the_run_sees_one_start_and_one_end():
    runtime = engine(graph())
    runner = Legs(runtime, legs=3)
    runtime.runner = runner
    run_id = await launched(runtime, **one_day())
    began = time.monotonic()
    reports = await legs(runtime, run_id)
    assert outcomes(reports) == ["continued", "continued", "succeeded"]
    assert [(r.leg, r.carried) for r in runner.requests] == [
        (1, None),
        (2, Carried({"cursor": "p1"}, {"rows": 10})),
        (3, Carried({"cursor": "p2"}, {"rows": 20})),
    ]
    for request in runner.requests:
        # Each leg's budget counts from its own worker's start, on the monotonic clock, and
        # knows when the platform stops that invocation.
        assert request.budget is not None
        assert began < request.budget.deadline - LEG_BUDGET_SECONDS <= time.monotonic()
        assert request.budget.limit == (
            request.budget.deadline - LEG_BUDGET_SECONDS + FUNCTION_MAX_DURATION_SECONDS
        )
        assert request.budget.sleep is runtime.sleep
    events = await runtime.ledger.events(run_id)
    assert [e for e in events if isinstance(e, StepStarted)] == [
        StepStarted(AttemptId(DAY, 1), runtime.clock())
    ], "a later leg records no second start"
    assert len([e for e in events if isinstance(e, StepSucceeded)]) == 1
    step = await step_view(runtime, run_id)
    assert (step["state"], step["outputs"][0]["rows"]) == ("succeeded", 30)
    assert [(a["attempt"], a["outcome"]) for a in step["attempts"]] == [(1, "succeeded")]
    log = await orchestration.log_view(runtime, run_id, DAY)
    assert log["tail"].split("\n") == [
        "INFO page 1",
        "segmentstream engine: leg 1: 10 rows staged",
        "INFO page 2",
        "segmentstream engine: leg 2: 20 rows staged",
        "INFO page 3",
        "segmentstream engine: leg 3",
    ]


@pytest.mark.anyio
async def test_a_legs_log_tail_keeps_the_last_lines_of_every_leg_and_the_full_error():
    runtime = engine(graph())

    class Noisy(Legs):
        async def run(self, request: StepRequest) -> StepOutcome:
            outcome = await super().run(request)
            self.last_log = SimpleNamespace(
                lines=tuple(f"leg {request.leg} line {n}" for n in range(150))
            )
            if request.leg == 2:
                return StepOutcome(error="E" * 3_000, retryable=False)
            return outcome

    runtime.runner = Noisy(runtime, legs=3)
    run_id = await launched(runtime, **one_day())
    assert outcomes(await legs(runtime, run_id)) == ["continued", "failed"]
    tail = (await orchestration.log_view(runtime, run_id, DAY))["tail"].split("\n")
    assert len(tail) == 201 and tail[-1] == "E" * 3_000, "the full error follows the bound"
    assert tail[-2] == "segmentstream engine: leg 2"
    assert tail[0] == "leg 1 line 102" and "segmentstream engine: leg 1: 10 rows staged" in tail


@pytest.mark.anyio
async def test_a_later_leg_of_a_superseded_attempt_writes_nothing():
    runtime = engine(pooled(1))
    runner = Legs(runtime, legs=3)
    runtime.runner = runner
    run_id = await launched(runtime, **pooled_day())
    first = await orchestration.execute_attempt(runtime, run_id, POOLED_DAY, 1)
    assert isinstance(first, orchestration.Continued)
    await orchestration.report_lost(runtime, run_id, POOLED_DAY, 1, "its workflow failed")
    seats = dict(runtime.ledger._leases)
    tail = await runtime.ledger.read_log(run_id, POOLED_DAY, 1)
    runtime.clock.now += timedelta(seconds=30)
    second = await orchestration.execute_attempt(
        runtime, run_id, POOLED_DAY, 1, leg=2, carried=first.carried
    )
    assert second is None and len(runner.requests) == 1
    assert runtime.ledger._leases == seats, "no seat renewed"
    assert await runtime.ledger.read_log(run_id, POOLED_DAY, 1) == tail


@pytest.mark.anyio
async def test_a_runner_that_lets_the_legs_end_escape_continues_from_what_it_was_given():
    """``LegEnded`` is never a failure: the next leg starts from this leg's envelope."""
    runtime = engine(graph())

    class Escaping(Legs):
        async def run(self, request: StepRequest) -> StepOutcome:
            self.requests.append(request)
            if request.leg < 3:
                raise LegEnded()
            return StepOutcome((Output(request.step.asset, TARGET, 1),))

    runner = Escaping(runtime)
    runtime.runner = runner
    run_id = await launched(runtime, **one_day())
    assert outcomes(await legs(runtime, run_id)) == ["continued", "continued", "succeeded"]
    assert [(r.leg, r.carried) for r in runner.requests] == [
        (1, None),
        (2, Carried()),
        (3, Carried()),
    ]
    assert (await step_view(runtime, run_id))["failures"] == 0


# ---- what a leg may carry -------------------------------------------------------------------

AT_THE_BOUND = "x" * (MAX_CONTINUATION_BYTES - 2)
OVER = "x" * (MAX_CONTINUATION_BYTES - 1)
ENGINE_OVER = {"s": "x" * MAX_ENGINE_STATE_BYTES}


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("carried", "error"),
    [
        (
            Carried(OVER),
            "the author's continuation is 262,145 bytes encoded, over its bound of 262,144",
        ),
        (
            Carried(engine=ENGINE_OVER),
            "the runner's state is 1,048,584 bytes encoded, over its bound of 1,048,576",
        ),
        (
            Carried(("p", 1)),
            "the author's continuation is refused: it does not survive a JSON round trip",
        ),
        (
            Carried({1: "p"}),
            "the author's continuation is refused: it does not survive a JSON round trip",
        ),
        (Carried(engine={"rows": float("nan")}), "the runner's state is refused: not JSON"),
        (Carried(engine={"at": object()}), "the runner's state is refused: not JSON"),
    ],
    ids=["author-over", "engine-over", "tuple", "int-key", "nan", "object"],
)
async def test_a_leg_that_hands_on_what_cannot_be_carried_fails_without_a_retry(carried, error):
    runtime = engine(graph())

    class Handing(Legs):
        async def run(self, request: StepRequest) -> StepOutcome:
            self.requests.append(request)
            return StepOutcome(continuation=carried)

    runtime.runner = Handing(runtime)
    run_id = await launched(runtime, **one_day())
    assert outcomes(await legs(runtime, run_id)) == ["failed"]
    step = await step_view(runtime, run_id)
    assert step["state"] == "failed", "the policy allows a retry, which this failure skips"
    assert step["error"].startswith(f"{orchestration.CONTINUATION_REFUSED}: {error}")


@pytest.mark.anyio
async def test_a_continuation_at_its_bound_is_carried():
    assert len(encoded_json(AT_THE_BOUND)) == MAX_CONTINUATION_BYTES
    runtime = engine(graph())

    class Handing(Legs):
        async def run(self, request: StepRequest) -> StepOutcome:
            self.requests.append(request)
            if request.leg == 1:
                return StepOutcome(continuation=Carried(AT_THE_BOUND, {"n": [1, 2.5, True, None]}))
            return StepOutcome((Output(request.step.asset, TARGET, 1),))

    runner = Handing(runtime)
    runtime.runner = runner
    run_id = await launched(runtime, **one_day())
    assert outcomes(await legs(runtime, run_id)) == ["continued", "succeeded"]
    assert runner.requests[1].carried == Carried(AT_THE_BOUND, {"n": [1, 2.5, True, None]})


@pytest.mark.anyio
async def test_too_many_legs_fail_the_attempt_for_good_with_the_count():
    runtime = engine(graph())
    runtime.runner = Legs(runtime, legs=10**6)
    run_id = await launched(runtime, **one_day())
    assert outcomes(await legs(runtime, run_id, most=2)) == ["continued", "continued"]
    report = await orchestration.report_too_many_legs(runtime, run_id, DAY, 1, MAX_LEGS)
    assert report is not None and report.outcome == "failed"
    step = await step_view(runtime, run_id)
    assert step["state"] == "failed"
    assert step["error"] == (
        "too many legs: the attempt ran 1,000 legs, the most an attempt runs, and its last still "
        "asked for another"
    )
    assert await orchestration.report_too_many_legs(runtime, run_id, DAY, 1, MAX_LEGS) is None


# ---- seats across legs --------------------------------------------------------------------


def pooled_day() -> dict:
    return days_of_a(1, "bronze/p")


def seat_expiry(runtime: Runtime, step_id: str = POOLED_DAY, attempt: int = 1):
    ledger = runtime.ledger
    assert isinstance(ledger, MemoryLedger)
    for (_, step, number), (_, expires) in ledger._leases.items():
        if (step, number) == (step_id, attempt):
            return expires
    return None


@pytest.mark.anyio
async def test_a_legs_seat_is_renewed_when_it_starts_and_again_when_it_ends():
    runtime = engine(pooled(1), lease_seconds=900.0)
    runner = Legs(runtime, legs=2, seconds=500.0)
    runtime.runner = runner
    run_id = await launched(runtime, **pooled_day())
    first = await orchestration.execute_attempt(runtime, run_id, POOLED_DAY, 1)
    assert isinstance(first, orchestration.Continued)
    # The leg ran 500 s on the runtime's clock: its end renewed the seat for a full lease.
    assert seat_expiry(runtime) == runtime.clock() + timedelta(seconds=900)
    runtime.clock.now += timedelta(seconds=800)  # past the lease its start took
    expiries: list[object] = []

    class Watching(Legs):
        async def run(self, request: StepRequest) -> StepOutcome:
            expiries.append(seat_expiry(runtime))
            return await super().run(request)

    watching = Watching(runtime, legs=2, seconds=500.0)
    runtime.runner = watching
    began = runtime.clock()
    second = await orchestration.execute_attempt(
        runtime, run_id, POOLED_DAY, 1, leg=2, carried=first.carried
    )
    assert second is not None and second.outcome == "succeeded"
    assert expiries == [began + timedelta(seconds=900)], "renewed before the leg's work"
    assert seat_expiry(runtime) is None, "the outcome its worker recorded freed the seat"


@pytest.mark.anyio
async def test_a_later_leg_whose_seat_expired_in_a_full_pool_fails_retryably():
    runtime = engine(pooled(1), lease_seconds=900.0)
    runner = Legs(runtime, legs=2)
    runtime.runner = runner
    run_id = await launched(runtime, **pooled_day())
    first = await orchestration.execute_attempt(runtime, run_id, POOLED_DAY, 1)
    assert isinstance(first, orchestration.Continued)
    runtime.clock.now += timedelta(seconds=901)
    # Another worker took the pool's one seat once the lease proved this one stopped.
    assert await runtime.ledger.admit(
        "other-run", POOLED_DAY, 1, at=runtime.clock(), pool="api", limit=1, ttl_seconds=900.0
    )
    report = await orchestration.execute_attempt(
        runtime, run_id, POOLED_DAY, 1, leg=2, carried=first.carried
    )
    assert report is not None and report.outcome == "failed" and len(runner.requests) == 1
    step = await step_view(runtime, run_id, POOLED_DAY)
    assert step["state"] == "retrying"
    assert step["error"] == (
        "pool seat lost: leg 2 found the attempt's seat in pool api expired and the pool full"
    )


@pytest.mark.anyio
async def test_a_later_leg_whose_seat_expired_retakes_a_free_one_and_works():
    runtime = engine(pooled(1), lease_seconds=900.0)
    runner = Legs(runtime, legs=2)
    runtime.runner = runner
    run_id = await launched(runtime, **pooled_day())
    first = await orchestration.execute_attempt(runtime, run_id, POOLED_DAY, 1)
    runtime.clock.now += timedelta(seconds=901)
    assert seat_expiry(runtime) < runtime.clock()
    report = await orchestration.execute_attempt(
        runtime, run_id, POOLED_DAY, 1, leg=2, carried=first.carried
    )
    assert report is not None and report.outcome == "succeeded" and len(runner.requests) == 2


# ---- cancellation at a leg boundary ---------------------------------------------------------


class Hooked(Legs):
    """:class:`Legs` with the optional hook that stops what an attempt left running."""

    def __init__(self, runtime: Runtime, failing: bool = False) -> None:
        super().__init__(runtime, legs=3)
        self.failing = failing

    async def cancel(self, request: StepRequest) -> None:
        self.cancelled.append(request)
        if self.failing:
            raise ConnectionError("warehouse unreachable")


@pytest.mark.anyio
@pytest.mark.parametrize("hook", ["none", "hook", "failing hook"])
async def test_a_run_being_cancelled_stops_a_multi_leg_attempt_at_its_next_leg(hook, capsys):
    runtime = engine(pooled(1))
    runner = Legs(runtime, legs=3) if hook == "none" else Hooked(runtime, hook == "failing hook")
    runtime.runner = runner
    run_id = await launched(runtime, **pooled_day())
    first = await orchestration.execute_attempt(runtime, run_id, POOLED_DAY, 1)
    assert isinstance(first, orchestration.Continued)
    assert await orchestration.cancel(runtime, run_id) is None
    assert (await orchestration.run_view(runtime, run_id))["state"] == "cancelling"
    seat = seat_expiry(runtime)
    report = await orchestration.execute_attempt(
        runtime, run_id, POOLED_DAY, 1, leg=2, carried=first.carried
    )
    assert report is not None and report.outcome == "failed"
    assert [r.leg for r in runner.requests] == [1], "the leg did no work"
    expected = [] if hook == "none" else [(2, first.carried)]
    assert [(r.leg, r.carried) for r in runner.cancelled] == expected
    step = await step_view(runtime, run_id, POOLED_DAY)
    # Stopped by the cancellation, the step ends cancelled and so does its run, which has no
    # other step to cancel; the attempt itself shows how it ended.
    assert step["state"] == "cancelled"
    assert step["error"] == (
        "attempt cancelled: the run is being cancelled, so the attempt stopped before its leg 2"
    )
    assert [(a["attempt"], a["outcome"]) for a in step["attempts"]] == [(1, "failed")]
    assert (await orchestration.run_view(runtime, run_id))["state"] == "cancelled"
    assert seat_expiry(runtime) == seat, "its seat waits for its lease"
    if hook == "failing hook":
        assert "warehouse unreachable" in capsys.readouterr().err


# ---- a delay before the next leg ---------------------------------------------------------


class Delayed(Legs):
    """Asks, in leg 1, for its next leg ``after`` seconds later; with ``fenced``, leg 1 ends
    inside its publish fence, keeping its publication seat as a leg the budget ended does."""

    def __init__(self, runtime: Runtime, after: object, *, fenced: bool = False) -> None:
        super().__init__(runtime, legs=2)
        self.after = after
        self.fenced = fenced

    async def run(self, request: StepRequest) -> StepOutcome:
        self.requests.append(request)
        self.last_log = SimpleNamespace(lines=(f"INFO page {request.leg}",))
        if request.leg > 1:
            return StepOutcome((Output(request.step.asset, TARGET, 20),))
        if self.fenced:
            try:
                async with request.publish(TARGET) as publication:
                    await publication.next_id("EU")
                    raise LegEnded()
            except LegEnded:
                pass
        return StepOutcome(
            continuation=Carried({"cursor": "p1"}, {"rows": 10}),
            after_seconds=self.after,
            progress="10 rows staged",
        )


@pytest.mark.anyio
@pytest.mark.parametrize("fenced", [False, True], ids=["pool", "pool-and-publication"])
async def test_a_leg_that_asks_for_a_delay_holds_its_seats_through_the_wait(fenced):
    """The leg returns the delay beside its continuation, never inside it, and renews its pool
    seat (and the publication seat it kept) for the delay plus a full lease: no other step takes
    the pool's one seat during the wait, the next leg renews it as any leg does, and the
    outcome frees it."""
    runtime = engine(pooled(1), lease_seconds=900.0, table_publication_limit=1)
    runner = Delayed(runtime, 1800, fenced=fenced)
    runtime.runner = runner
    run_id = await launched(runtime, **pooled_day())
    first = await orchestration.execute_attempt(runtime, run_id, POOLED_DAY, 1)
    assert isinstance(first, orchestration.Continued)
    assert first.after_seconds == 1800.0
    assert first.to_dict() == {
        "continuation": {"author": {"cursor": "p1"}, "engine": {"rows": 10}},
        "afterSeconds": 1800.0,
    }
    ended = runtime.clock()
    assert seat_expiry(runtime) == ended + timedelta(seconds=900 + 1800)
    pool = orchestration.publication_pool(TARGET)
    ledger = runtime.ledger
    assert isinstance(ledger, MemoryLedger)
    publication = ledger._publication_leases.get((run_id, POOLED_DAY, 1))
    if fenced:
        assert publication == (pool, ended + timedelta(seconds=900 + 1800))
    else:
        assert publication is None, "it held none, and a renewal takes none"
    log = (await orchestration.log_view(runtime, run_id, POOLED_DAY))["tail"].split("\n")
    assert log == [
        "INFO page 1",
        "segmentstream engine: leg 1: 10 rows staged; waiting 1,800 s, until about "
        "2026-01-10 09:30:00 UTC",
    ]
    # Just before the seat's expiry, at the end of the delay plus all but a second of a lease:
    # the pool is still full.
    runtime.clock.now += timedelta(seconds=1800 + 899)
    assert not await runtime.ledger.admit(
        "other-run", POOLED_DAY, 1, at=runtime.clock(), pool="api", limit=1, ttl_seconds=900.0
    ), "another step cannot take the seat during the wait"
    if fenced:
        assert not await runtime.ledger.seat_publication(
            "other-run", POOLED_DAY, 1, at=runtime.clock(), pool=pool, limit=1, ttl_seconds=900.0
        ), "nor the publication seat"
    began = runtime.clock()
    second = await orchestration.execute_attempt(
        runtime, run_id, POOLED_DAY, 1, leg=2, carried=first.carried
    )
    assert second is not None and second.outcome == "succeeded"
    assert runner.requests[1].carried == Carried({"cursor": "p1"}, {"rows": 10}), (
        "the next leg sees only the envelope"
    )
    assert seat_expiry(runtime) is None, "the outcome its worker recorded freed the seat"
    assert await runtime.ledger.admit(
        "other-run", POOLED_DAY, 1, at=began, pool="api", limit=1, ttl_seconds=900.0
    ), "another step takes the seat once the attempt ended"


@pytest.mark.anyio
async def test_a_leg_without_a_delay_renews_its_seat_for_one_lease_and_reports_none():
    runtime = engine(pooled(1), lease_seconds=900.0)
    runtime.runner = Delayed(runtime, None)
    run_id = await launched(runtime, **pooled_day())
    first = await orchestration.execute_attempt(runtime, run_id, POOLED_DAY, 1)
    assert isinstance(first, orchestration.Continued) and first.after_seconds is None
    assert "afterSeconds" not in first.to_dict()
    assert seat_expiry(runtime) == runtime.clock() + timedelta(seconds=900)
    tail = (await orchestration.log_view(runtime, run_id, POOLED_DAY))["tail"]
    assert tail.split("\n")[-1] == "segmentstream engine: leg 1: 10 rows staged"


@pytest.mark.anyio
async def test_the_attempt_waits_out_the_delay_between_its_legs():
    runtime = engine(pooled(1), lease_seconds=900.0)
    runner = Delayed(runtime, 600.5)
    runtime.runner = runner
    run_id = await launched(runtime, **pooled_day())
    began = runtime.clock()
    assert outcomes(await legs(runtime, run_id, POOLED_DAY)) == ["continued", "succeeded"]
    assert runtime.clock() == began + timedelta(seconds=600.5)


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("after", "error"),
    [
        (0, "greater than 0; it is 0"),
        (-30, "greater than 0; it is -30"),
        (float("nan"), "finite number of seconds greater than 0; it is nan"),
        (float("inf"), "finite number of seconds greater than 0; it is inf"),
        (MAX_CONTINUE_AFTER_SECONDS + 1, "at most 3,600; it is 3,601"),
        (True, "a number of seconds, not bool"),
        ("60", "a number of seconds, not str"),
    ],
    ids=["zero", "negative", "nan", "inf", "over", "bool", "str"],
)
async def test_a_leg_that_hands_on_a_delay_that_cannot_be_waited_fails_without_a_retry(
    after, error
):
    runtime = engine(pooled(1))
    runner = Delayed(runtime, after)
    runtime.runner = runner
    run_id = await launched(runtime, **pooled_day())
    assert outcomes(await legs(runtime, run_id, POOLED_DAY)) == ["failed"]
    step = await step_view(runtime, run_id, POOLED_DAY)
    assert step["state"] == "failed", "the policy allows a retry, which this failure skips"
    assert step["error"].startswith(
        f"{orchestration.CONTINUATION_REFUSED}: the delay before the next leg is refused: "
    )
    assert error in step["error"]
    assert seat_expiry(runtime) is None


@pytest.mark.anyio
async def test_an_attempt_waits_only_while_its_run_expects_it_and_is_not_being_cancelled():
    runtime = engine(pooled(1, retries=2))
    runtime.runner = Delayed(runtime, 1800)
    run_id = await launched(runtime, **pooled_day())
    first = await orchestration.execute_attempt(runtime, run_id, POOLED_DAY, 1)
    assert isinstance(first, orchestration.Continued)
    assert await orchestration.waits(runtime, run_id, POOLED_DAY, 1)
    assert not await orchestration.waits(runtime, run_id, POOLED_DAY, 2), "not its attempt"
    assert not await orchestration.waits(runtime, "no-such-run", POOLED_DAY, 1)
    await orchestration.report_lost(runtime, run_id, POOLED_DAY, 1, "its workflow failed")
    assert not await orchestration.waits(runtime, run_id, POOLED_DAY, 1), "superseded"

    other = await launched(runtime, **pooled_day())
    runtime.clock.now += timedelta(seconds=10_000)  # the first run's seat expired
    assert isinstance(
        await orchestration.execute_attempt(runtime, other, POOLED_DAY, 1),
        orchestration.Continued,
    )
    assert await orchestration.cancel(runtime, other) is None
    assert not await orchestration.waits(runtime, other, POOLED_DAY, 1), "being cancelled"


class Waker:
    def __init__(self, failing: set[str] | None = None, seconds: float = 0.0) -> None:
        self.woken: list[tuple[str, str, int]] = []
        self.failing = failing or set()
        self.seconds = seconds

    async def wake(self, run_id: str, step_id: str, attempt: int) -> None:
        if self.seconds:
            await asyncio.sleep(self.seconds)
        if step_id in self.failing:
            raise ConnectionError("workflow runtime unreachable")
        self.woken.append((run_id, step_id, attempt))


@pytest.mark.anyio
async def test_a_cancellation_wakes_every_running_attempt_and_a_repeat_wakes_them_again(capsys):
    runtime = engine(graph())
    runtime.runner = Legs(runtime, legs=2)
    record, _, launch = await started(runtime, **days_of_a(3))
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert len(tick.launched) == 3
    running = list(tick.launched[:2])
    for step_id in running:
        await orchestration.execute_attempt(runtime, record.id, step_id, 1)
    waker = Waker(failing={running[1]})
    assert await orchestration.cancel(runtime, record.id, waker=waker) is None
    assert waker.woken == [(record.id, running[0], 1)], "the ready step had not started"
    assert f"{running[1]} attempt 1 not woken for the cancellation" in capsys.readouterr().err
    waker.failing.clear()
    rejection = await orchestration.cancel(runtime, record.id, waker=waker)
    assert rejection is not None, "a cancellation already asked for is refused again"
    assert sorted(waker.woken[1:]) == sorted((record.id, step, 1) for step in running)


@pytest.mark.anyio
async def test_a_cancellations_wakes_keep_to_the_recovery_budget(capsys):
    runtime = engine(graph(), recovery_budget_seconds=0.2)
    runtime.runner = Legs(runtime, legs=2)
    record, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    await orchestration.execute_attempt(runtime, record.id, DAY, 1)
    waker = Waker(seconds=5.0)
    began = time.monotonic()
    assert await orchestration.cancel(runtime, record.id, waker=waker) is None
    assert time.monotonic() - began < 2.0 and waker.woken == []
    assert "not all woken for the cancellation within 0.2 s" in capsys.readouterr().err
    assert (await orchestration.run_view(runtime, record.id))["state"] == "cancelling"


@pytest.mark.anyio
async def test_a_cancellation_of_a_run_that_ended_wakes_nothing():
    runtime = engine(graph())
    runtime.runner = Legs(runtime, legs=1)
    run_id = await launched(runtime, **one_day())
    assert outcomes(await legs(runtime, run_id)) == ["succeeded"]
    waker = Waker()
    assert await orchestration.cancel(runtime, run_id, waker=waker) is not None
    assert waker.woken == []


# ---- the publication fence across legs ------------------------------------------------------


class Fenced(Legs):
    """Commits as the BigQuery warehouse does across legs: in leg 1 it submits ``jobs`` commit
    jobs and its budget ends while it waits on the last; in leg 2 it asks for every id again,
    as a replay does, then commits its next job and reports them all ended."""

    def __init__(self, runtime: Runtime, jobs: int = 1, *, escape: bool = False) -> None:
        super().__init__(runtime)
        self.jobs = jobs
        self.escape = escape
        self.ids: list[tuple[int, str]] = []
        self.prior: list[tuple[tuple[str, str], ...]] = []
        self.before_fence = None

    async def run(self, request: StepRequest) -> StepOutcome:
        self.requests.append(request)
        if self.before_fence is not None:
            await self.before_fence(request)
        try:
            async with request.publish(TARGET) as publication:
                self.prior.append(publication.prior)
                asked = [await publication.next_id("EU") for _ in range(self.jobs)]
                self.ids.extend((request.leg, job_id) for job_id in asked)
                if request.leg == 1:
                    for job_id in asked[:-1]:
                        publication.ended(job_id)
                    raise LegEnded()
                asked.append(await publication.next_id("EU"))
                self.ids.append((request.leg, asked[-1]))
                for job_id in asked:
                    publication.ended(job_id)
        except LegEnded:
            if self.escape:
                raise
            return StepOutcome(continuation=Carried(engine={"journal": asked}))
        return StepOutcome((Output(request.step.asset, TARGET, 1),))


def publication_seat(runtime: Runtime, run_id: str, attempt: int = 1):
    ledger = runtime.ledger
    assert isinstance(ledger, MemoryLedger)
    return ledger._publication_leases.get((run_id, DAY, attempt))


def registered(runtime: Runtime, run_id: str) -> dict:
    ledger = runtime.ledger
    assert isinstance(ledger, MemoryLedger)
    return {key[2:]: value for key, value in ledger._publish_jobs.items() if key[0] == run_id}


@pytest.mark.anyio
@pytest.mark.parametrize("escape", [False, True], ids=["caught", "escaped"])
async def test_a_leg_ended_in_its_fence_keeps_its_publication_seat_and_the_next_retakes_it(
    escape,
):
    runtime = engine(graph(), lease_seconds=900.0, table_publication_limit=1)
    runner = Fenced(runtime, jobs=2, escape=escape)
    runtime.runner = runner
    run_id = await launched(runtime, **one_day())
    first = await orchestration.execute_attempt(runtime, run_id, DAY, 1)
    assert isinstance(first, orchestration.Continued)
    pool = orchestration.publication_pool(TARGET)
    assert publication_seat(runtime, run_id) == (pool, runtime.clock() + timedelta(seconds=900))
    m0, m1 = (orchestration.publish_job_id(run_id, DAY, 1, n) for n in range(2))
    assert registered(runtime, run_id) == {(1, 0): (m0, "EU"), (1, 1): (m1, "EU")}
    # The seat counts against the table's bound while its job runs: another commit waits.
    assert not await runtime.ledger.seat_publication(
        "other", DAY, 1, at=runtime.clock(), pool=pool, limit=1, ttl_seconds=900.0
    )
    runtime.clock.now += timedelta(seconds=600)
    second = await orchestration.execute_attempt(
        runtime, run_id, DAY, 1, leg=2, carried=first.carried
    )
    assert second is not None and second.outcome == "succeeded"
    m2 = orchestration.publish_job_id(run_id, DAY, 1, 2)
    assert runner.ids == [(1, m0), (1, m1), (2, m0), (2, m1), (2, m2)], "the same ids again"
    assert registered(runtime, run_id) == {
        (1, 0): (m0, "EU"),
        (1, 1): (m1, "EU"),
        (1, 2): (m2, "EU"),
    }, "each registered once"
    assert runner.prior == [(), ()], "prior lists only older attempts' jobs"
    assert publication_seat(runtime, run_id) is None, "every job ended: the seat is freed"
    expected = Carried(engine={"journal": [m0, m1]}) if not escape else Carried()
    assert runner.requests[1].carried == expected


@pytest.mark.anyio
async def test_a_leg_refused_at_its_fence_keeps_the_seat_its_earlier_legs_job_may_still_hold(
    capsys,
):
    """Its earlier leg's job may still run, so a leg that never asks for it again frees nothing,
    and the log says what becomes of the seat."""
    runtime = engine(graph(), lease_seconds=900.0)
    runner = Fenced(runtime)
    runtime.runner = runner
    run_id = await launched(runtime, **one_day())
    first = await orchestration.execute_attempt(runtime, run_id, DAY, 1)

    async def superseded(request: StepRequest) -> None:
        if request.leg == 2:
            await orchestration.report_lost(runtime, run_id, DAY, 1, "its workflow failed")

    runner.before_fence = superseded
    second = await orchestration.execute_attempt(
        runtime, run_id, DAY, 1, leg=2, carried=first.carried
    )
    assert second is None
    assert publication_seat(runtime, run_id) is not None, "kept until its lease expires"
    logged = capsys.readouterr().err
    assert "may run: freed once the warehouse reports them ended" in logged, logged
    assert "else when its lease expires" in logged


@pytest.mark.anyio
async def test_a_later_leg_asking_for_a_registered_id_in_another_location_is_refused():
    runtime = engine(graph())

    class Moving(Fenced):
        async def run(self, request: StepRequest) -> StepOutcome:
            if request.leg == 1:
                return await super().run(request)
            async with request.publish(TARGET) as publication:
                await publication.next_id("US")
            raise AssertionError("unreachable")

    runtime.runner = Moving(runtime)
    run_id = await launched(runtime, **one_day())
    first = await orchestration.execute_attempt(runtime, run_id, DAY, 1)
    second = await orchestration.execute_attempt(
        runtime, run_id, DAY, 1, leg=2, carried=first.carried
    )
    assert second is not None and second.outcome == "failed"
    error = (await step_view(runtime, run_id))["error"]
    assert error.startswith(PublicationUnavailable.__name__) and "registered in EU" in error


@pytest.mark.anyio
async def test_a_one_leg_commit_registers_and_releases_as_before():
    runtime = engine(graph())

    class Once(Fenced):
        async def run(self, request: StepRequest) -> StepOutcome:
            async with request.publish(TARGET) as publication:
                job_id = await publication.next_id("EU")
                publication.ended(job_id)
            return StepOutcome((Output(request.step.asset, TARGET, 1),))

    runtime.runner = Once(runtime)
    run_id = await launched(runtime, **one_day())
    report = await orchestration.execute_attempt(runtime, run_id, DAY, 1)
    assert report is not None and report.outcome == "succeeded"
    assert publication_seat(runtime, run_id) is None
    assert list(registered(runtime, run_id)) == [(1, 0)]


# ---- the coordinator's sleep while nothing changes -----------------------------------------


@pytest.mark.anyio
async def test_quiet_ticks_lengthen_the_coordinators_sleep_and_news_resets_it():
    runtime = engine(graph(), tick_seconds=15.0)
    record, _, launch = await started(runtime, **one_day())

    async def tick(seen, quiet, **options):
        return await orchestration.advance(
            runtime, record.id, launcher=launch, seen=seen, quiet_seconds=quiet, **options
        )

    first = await tick(None, None)
    assert (first.launched, first.quiet_seconds, first.sleep_seconds) == ((DAY,), None, 15.0)
    await orchestration.record(runtime, record.id, StepStarted(AttemptId(DAY, 1), runtime.clock()))
    grown = await tick(first.events, None)
    assert (grown.quiet_seconds, grown.sleep_seconds) == (None, 15.0), "the log grew: news"
    sleeps, last = [], grown
    for _ in range(6):
        last = await tick(last.events, last.quiet_seconds)
        sleeps.append((last.quiet_seconds, last.sleep_seconds))
    assert (
        sleeps
        == [(30.0, 30.0), (60.0, 60.0), (120.0, 120.0), (240.0, 240.0)] + [(300.0, 300.0)] * 2
    )
    assert last.to_dict()["quietSeconds"] == 300.0
    # A tick that asks about no attempt is not quiet: a ping woke it.
    pinged = await tick(last.events, last.quiet_seconds, reconcile=False)
    assert (pinged.quiet_seconds, pinged.sleep_seconds) == (None, 15.0)
    # Nor is one whose attempt's workflow is not running.
    launch.status[launch.child(DAY, 1)] = "unreachable"
    unknown = await tick(last.events, last.quiet_seconds)
    assert (unknown.quiet_seconds, unknown.sleep_seconds) == (None, 15.0)
    launch.status[launch.child(DAY, 1)] = "running"
    quiet = await tick(unknown.events, None)
    assert quiet.quiet_seconds == 30.0
    # The attempt's outcome is news, and the run's end.
    await orchestration.record(
        runtime, record.id, StepSucceeded(AttemptId(DAY, 1), (), runtime.clock())
    )
    ended = await tick(quiet.events, quiet.quiet_seconds)
    assert ended.terminal and ended.quiet_seconds is None


@pytest.mark.anyio
async def test_a_quiet_coordinator_still_wakes_for_a_retry_due_sooner():
    runtime = engine(graph(), tick_seconds=15.0)
    record, _, launch = await started(runtime, **days_of_a(2))
    first = await orchestration.advance(runtime, record.id, launcher=launch)
    assert len(first.launched) == 2
    second_day = first.launched[1]
    for step_id in first.launched:
        started_ = StepStarted(AttemptId(step_id, 1), runtime.clock())
        await orchestration.record(runtime, record.id, started_)
    failed = StepFailed(AttemptId(second_day, 1), "flaky", True, runtime.clock())
    await orchestration.record(runtime, record.id, failed)
    news = await orchestration.advance(runtime, record.id, launcher=launch, seen=first.events)
    assert news.quiet_seconds is None
    quiet = await orchestration.advance(
        runtime, record.id, launcher=launch, seen=news.events, quiet_seconds=240.0
    )
    assert (quiet.quiet_seconds, quiet.sleep_seconds) == (300.0, 10.0), "the retry is due in 10 s"


@pytest.mark.anyio
async def test_a_coordinator_waiting_for_a_pool_seat_keeps_its_short_sleep():
    runtime = engine(pooled(1), tick_seconds=15.0)
    record, _, launch = await started(runtime, **days_of_a(2, "bronze/p"))
    first = await orchestration.advance(runtime, record.id, launcher=launch)
    assert first.launched == (POOLED_DAY,)
    waiting = await orchestration.advance(
        runtime, record.id, launcher=launch, seen=first.events, quiet_seconds=240.0
    )
    assert (waiting.quiet_seconds, waiting.sleep_seconds) == (None, 5.0)


def days_of_a(count: int, asset: str = "bronze/a") -> dict:
    first = one_day()["start"]
    return dict(job=None, assets=[asset], start=first, end=first + timedelta(days=count - 1))
