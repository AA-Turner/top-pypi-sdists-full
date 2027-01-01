"""s.NonRetryableError: a failure of a step's own code that its retry policy does not retry.

The class itself, then the SegmentStream engine's runner for every kind of step it runs, then
whole runs over the in-memory ledger. The Dagster path is in ``test_authoring_execution``, a
row ingestion's later calls across legs in ``test_engine_continuation``, and the local world
(what ``segmentstream dev`` runs) in ``test_engine_service``.
"""

from collections.abc import Callable, Iterator
from datetime import timedelta

import ibis.expr.types as ir
import pytest
from engine_fakes import Children
from test_engine_execution import NOW, FakeWarehouse, _Clock, request, runner_for

import segmentstream as s
from segmentstream.engine import orchestration
from segmentstream.engine.core import Selection
from segmentstream.engine.execution import DefinitionsRunner
from segmentstream.engine.ledger import MemoryLedger
from segmentstream.engine.project import PROJECT_ATTRIBUTE
from segmentstream.engine.runtime import Runtime

U = s.Partitioning.Unpartitioned
POLICY = s.RetryPolicy(max_retries=3)


class ProviderRefused(RuntimeError):
    """A workspace's own exception, whose constructor takes more than a message."""

    def __init__(self, message: str, *, status: int, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.retry_after = retry_after


class RateLimited(ProviderRefused, s.NonRetryableError):
    """The provider blocked us; asking again now would extend the block."""


class Blocked(s.NonRetryableError, ProviderRefused):
    """The same, with the bases the other way round."""


class BadArgument(TypeError, s.NonRetryableError):
    """Final, and a TypeError too, which the runner otherwise refuses as a code error."""


@pytest.fixture
def anyio_backend():
    return "asyncio"


# ---- the class -------------------------------------------------------------------------------


def test_it_is_an_ordinary_exception_taking_a_message():
    error = s.NonRetryableError("The provider rejected the token.")
    assert isinstance(error, Exception) and not isinstance(error, RuntimeError)
    assert str(error) == "The provider rejected the token." and error.args == (str(error),)
    assert "NonRetryableError" in s.__all__


def test_a_subclass_combines_with_a_workspace_hierarchy_whatever_its_constructor_takes():
    limited = RateLimited("orders: rate limited", status=429, retry_after=30.0)
    assert isinstance(limited, s.NonRetryableError) and isinstance(limited, ProviderRefused)
    assert isinstance(limited, RuntimeError)
    assert (str(limited), limited.status, limited.retry_after) == (
        "orders: rate limited",
        429,
        30.0,
    )
    blocked = Blocked("orders: blocked", status=403)
    assert isinstance(blocked, ProviderRefused) and blocked.status == 403
    assert str(blocked) == "orders: blocked"
    assert isinstance(BadArgument("no such field"), TypeError)


def test_raised_from_an_error_it_keeps_its_cause():
    cause = PermissionError("401 Unauthorized")
    with pytest.raises(s.NonRetryableError) as raised:
        try:
            raise cause
        except PermissionError as error:
            raise s.NonRetryableError("The provider rejected the token.") from error
    assert raised.value.__cause__ is cause


# ---- the engine's runner, for every kind of step ---------------------------------------------


def final() -> BaseException:
    return RateLimited("the provider blocked us", status=429)


def final_from_cause() -> BaseException:
    try:
        raise PermissionError("401 Unauthorized")
    except PermissionError as error:
        try:
            raise s.NonRetryableError("The provider rejected the token.") from error
        except s.NonRetryableError as raised:
            return raised


def ordinary() -> BaseException:
    return RuntimeError("the provider dropped the connection")


def wrapping_final() -> BaseException:
    """An ordinary exception raised from a final one: only the raised type counts."""
    try:
        raise s.NonRetryableError("the provider blocked us")
    except s.NonRetryableError as error:
        try:
            raise RuntimeError("could not fetch the page") from error
        except RuntimeError as raised:
            return raised


def final_type_error() -> BaseException:
    return BadArgument("the provider has no field 'amount'")


#: Each error, whether the step's retry policy retries it, and how the ledger records it.
ERRORS: dict[str, tuple[Callable[[], BaseException], bool, str]] = {
    "final": (final, False, "RateLimited: the provider blocked us"),
    "final-from-cause": (
        final_from_cause,
        False,
        "NonRetryableError: The provider rejected the token.; "
        "caused by PermissionError: 401 Unauthorized",
    ),
    "final-type-error": (
        final_type_error,
        False,
        "BadArgument: the provider has no field 'amount'",
    ),
    "ordinary": (ordinary, True, "RuntimeError: the provider dropped the connection"),
    "wrapping-final": (
        wrapping_final,
        True,
        "RuntimeError: could not fetch the page; "
        "caused by NonRetryableError: the provider blocked us",
    ),
}

#: Each kind of step, the step that fails, and the step that must run first for its input.
KINDS = {
    "ingestion": ("bronze/rates", None),
    "rows": ("bronze/orders", None),
    "page": ("bronze/events", None),
    "model": ("gold/revenue", "bronze/rates"),
    "destination": ("destinations/export", "bronze/rates"),
    "check": ("bronze/rates:check:positive", "bronze/rates"),
}


def next_page(context: s.Context, fail: Callable[[str], None]) -> list[s.IngestionRow]:
    """A call of an ingestion that continues for four pages; the third call fails as "page"."""
    page = (context.continuation or {}).get("page", 0)
    if page == 2:
        fail("page")
    if page < 3:
        context.continue_with({"page": page + 1})
    return [{"id": page}]


def declare(kind: str, error: Callable[[], BaseException]):
    """A project whose step of ``kind`` raises ``error()`` from the author's own code: an
    ingestion's function before it returns rows, a row generator after its first row, the
    third call of an ingestion that continues, a model, a destination and a check."""

    def fail(where: str) -> None:
        if where == kind:
            raise error()

    @s.ingestion(tier=s.Tier.Bronze, partitioning=U, schema={"rate": "int64"}, retry_policy=POLICY)
    def rates() -> list[s.IngestionRow]:
        fail("ingestion")
        return [{"rate": 2}]

    @s.ingestion(tier=s.Tier.Bronze, partitioning=U, schema={"id": "int64"}, retry_policy=POLICY)
    def orders() -> Iterator[s.IngestionRow]:
        yield {"id": 1}
        fail("rows")
        yield {"id": 2}

    @s.ingestion(tier=s.Tier.Bronze, partitioning=U, schema={"id": "int64"}, retry_policy=POLICY)
    def events(context: s.Context) -> list[s.IngestionRow]:
        return next_page(context, fail)

    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"total": "int64"}, retry_policy=POLICY)
    def revenue(rates: ir.Table) -> ir.Table:
        fail("model")
        return rates.select(total=rates.rate * 10)

    @s.destination(connection="sheets", partitioning=U, retry_policy=POLICY)
    def export(rates: ir.Table) -> s.Delivery:
        fail("destination")
        return s.Delivery(sent=1, rejected=0)

    @s.asset_check(asset=rates, name="positive")
    def positive(rates: ir.Table) -> s.CheckResult:
        fail("check")
        return s.CheckResult(passed=True)

    return s.definitions(
        assets=[rates, orders, events, revenue, export],
        checks=[positive],
        engine=s.Engine.SegmentStream,
    )


@pytest.mark.anyio
@pytest.mark.parametrize("kind", list(KINDS))
@pytest.mark.parametrize("case", list(ERRORS))
async def test_the_runner_reports_a_non_retryable_error_final_and_every_other_retryable(
    tmp_path, kind, case
):
    """Whatever kind of step raises it, and however the SDK reads its rows or calls it again,
    the author's final error ends the attempt not retryable, recorded as any author error is;
    an ordinary one, even raised from a final one, stays retryable."""
    error, retryable, recorded = ERRORS[case]
    runner, graph, warehouse = runner_for(declare(kind, error), tmp_path)
    step, upstream = KINDS[kind]
    asset = step.split(":")[0]
    if upstream is not None:
        built = await runner.run(request(graph, Selection((upstream,)), upstream))
        assert built.succeeded, built.error
    writes = list(warehouse._writes)
    outcome = await runner.run(request(graph, Selection((asset,)), step))
    assert (outcome.succeeded, outcome.retryable) == (False, retryable), outcome
    assert outcome.error == recorded
    assert any("Traceback" in line for line in runner.last_log.lines), "logged as any failure"
    assert warehouse._writes == writes, "a failed step writes nothing"


# ---- whole runs: given up at once, what follows it, what it leaves --------------------------


def pipeline(failing: list[BaseException]):
    """An ingestion that raises the errors in ``failing``, one per call, until none is left; a
    model that reads it, and a model that reads it allowing its failure."""

    @s.ingestion(tier=s.Tier.Bronze, partitioning=U, schema={"id": "int64"}, retry_policy=POLICY)
    def orders() -> Iterator[s.IngestionRow]:
        yield {"id": 1}
        if failing:
            raise failing.pop(0)
        yield {"id": 2}

    @s.model(tier=s.Tier.Silver, partitioning=U, schema={"id": "int64"}, retry_policy=POLICY)
    def recent(orders: ir.Table) -> ir.Table:
        return orders.select(orders.id)

    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"rows": "int64"}, retry_policy=POLICY)
    def tally(orders: s.AllowFailure[ir.Table]) -> ir.Table:
        return orders.aggregate(rows=orders.id.count())

    return s.definitions(assets=[orders, recent, tally], engine=s.Engine.SegmentStream)


async def run_to_end(runtime: Runtime, fake: Children) -> dict:
    """Starts a run of every asset and runs its attempts as the coordinator launches them, past
    each retry's backoff; the run's view once it ended."""
    record = await orchestration.start_run(
        runtime,
        job=None,
        assets=["bronze/orders", "silver/recent", "gold/tally"],
        start=None,
        end=None,
        checks=False,
        starter=fake.coordinators,
    )
    for _ in range(20):
        tick = await orchestration.advance(runtime, record.id, launcher=fake)
        if tick.terminal:
            break
        for launched in tick.launched:
            view = await orchestration.run_view(runtime, record.id)
            attempt = next(step for step in view["steps"] if step["id"] == launched)["attempt"]
            await orchestration.execute_attempt(runtime, record.id, launched, attempt)
        runtime.clock.now += timedelta(seconds=60)  # past every backoff of the policy
    return await orchestration.run_view(runtime, record.id)


def steps(view: dict) -> dict[str, dict]:
    return {step["id"]: step for step in view["steps"]}


@pytest.mark.anyio
async def test_a_run_gives_a_non_retryable_step_up_at_once_and_skips_what_needs_it(tmp_path):
    """Allowed three retries, the ingestion fails once and is given up; its reader does not
    run, the reader that allows its failure runs on what the first run stored, and the target
    keeps that first run's rows: the failed attempt merged nothing."""
    failing: list[BaseException] = []
    project = getattr(pipeline(failing), PROJECT_ATTRIBUTE)
    warehouse = FakeWarehouse(tmp_path)
    fake = Children()
    runtime = Runtime(
        MemoryLedger(),
        DefinitionsRunner(project, warehouse),
        project.graph(),
        project,
        clock=_Clock(),
        workflow_status=fake,
    )
    first = await run_to_end(runtime, fake)
    assert first["state"] == "succeeded", first
    assert warehouse.rows("bronze__orders") == [(1,), (2,)]

    failing.append(RateLimited("the provider blocked us", status=429))
    view = await run_to_end(runtime, fake)
    assert view["state"] == "failed"
    orders = steps(view)["bronze/orders"]
    assert (orders["state"], orders["attempt"], orders["failures"]) == ("failed", 1, 1)
    assert [(a["attempt"], a["outcome"], a["retryable"]) for a in orders["attempts"]] == [
        (1, "failed", False)
    ]
    assert orders["attempts"][0]["error"] == "RateLimited: the provider blocked us"
    assert steps(view)["silver/recent"]["state"] == "pending", "not run after its upstream"
    assert steps(view)["gold/tally"]["state"] == "succeeded", "s.AllowFailure still runs"
    assert warehouse.rows("bronze__orders") == [(1,), (2,)], "nothing of the attempt merged"
    assert warehouse.rows("gold__tally") == [(2,)]


@pytest.mark.anyio
async def test_a_run_still_retries_an_ordinary_error_under_the_policy(tmp_path):
    failing: list[BaseException] = [wrapping_final(), ordinary()]
    project = getattr(pipeline(failing), PROJECT_ATTRIBUTE)
    fake = Children()
    runtime = Runtime(
        MemoryLedger(),
        DefinitionsRunner(project, FakeWarehouse(tmp_path)),
        project.graph(),
        project,
        clock=_Clock(),
        workflow_status=fake,
    )
    view = await run_to_end(runtime, fake)
    assert view["state"] == "succeeded", view
    orders = steps(view)["bronze/orders"]
    assert [(a["attempt"], a["outcome"], a.get("retryable")) for a in orders["attempts"]] == [
        (1, "failed", True),
        (2, "failed", True),
        (3, "succeeded", None),
    ]


_ = NOW
