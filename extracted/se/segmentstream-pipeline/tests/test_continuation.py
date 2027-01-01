"""``context.continuation`` and ``context.continue_with``: checked when given, kept per call."""

import enum
from collections.abc import Iterator
from datetime import date
from decimal import Decimal

import dagster as dg
import pytest
from test_authoring_execution import local_warehouse, warehouse  # noqa: F401 - fixture

import segmentstream as s
from segmentstream.authoring._continuation import (
    MAX_CONTINUATION_BYTES,
    MAX_CONTINUE_AFTER_SECONDS,
    CallContinuation,
    Continuable,
    ContinuationRefused,
    encode_continuation,
    with_continuation,
)

U = s.Partitioning.Unpartitioned


class Kind(enum.StrEnum):
    ORDERS = "orders"


@pytest.mark.parametrize(
    "state",
    [
        {"cursor": "abc", "page": 3},
        ["offset", 250, 2.5, True, None, {"nested": []}],
        "token",
        0,
        False,
        {"big": 2**70, "unicode": "Привет"},
    ],
)
def test_any_json_value_but_none_is_carried_unchanged(state: object) -> None:
    call = CallContinuation()
    call.ask(state)
    assert call.requested() == state
    assert call.encoded_size == len(encode_continuation(state))


@pytest.mark.parametrize(
    ("state", "reason"),
    [
        (None, "None would mean the call is the last"),
        ({"cursor": {1, 2}}, "cannot be encoded"),
        ({"at": date(2026, 1, 1)}, "cannot be encoded"),
        ({"amount": Decimal("1.5")}, "cannot be encoded"),
        ({"ratio": float("nan")}, "cannot be encoded"),
        ({"pages": (1, 2)}, "round trip unchanged"),
        ({1: "first"}, "round trip unchanged"),
        ({"kind": Kind.ORDERS}, "round trip unchanged"),
        ("\ud800", "cannot be encoded"),
    ],
)
def test_a_value_that_cannot_be_carried_is_refused_when_it_is_given(
    state: object, reason: str
) -> None:
    call = CallContinuation()
    with pytest.raises(ContinuationRefused, match=reason):
        call.ask(state)


def test_an_oversized_value_is_refused_with_its_measured_size() -> None:
    state = {"ids": "x" * MAX_CONTINUATION_BYTES}
    measured = MAX_CONTINUATION_BYTES + len('{"ids":""}')
    with pytest.raises(ContinuationRefused, match=f"this one is {measured:,}"):
        CallContinuation().ask(state)
    fits = {"ids": "x" * (MAX_CONTINUATION_BYTES - len('{"ids":""}'))}
    assert len(encode_continuation(fits)) == MAX_CONTINUATION_BYTES


def test_the_last_value_given_stands_and_later_changes_to_it_do_not() -> None:
    call = CallContinuation({"cursor": "a"})
    assert call.carried == {"cursor": "a"} and not call.asked
    first = {"cursor": "b"}
    call.ask(first)
    second = {"cursor": "c"}
    call.ask(second)
    second["cursor"] = "changed"
    assert call.asked and call.requested() == {"cursor": "c"}


def test_a_call_that_asked_for_nothing_was_the_last() -> None:
    call = CallContinuation({"cursor": "a"})
    assert call.requested() is None and call.encoded_size is None


def test_a_refusal_the_functions_code_caught_still_fails_the_call() -> None:
    call = CallContinuation()
    try:
        call.ask(("a", "tuple"))
    except Exception:  # noqa: BLE001 - the author's code swallowing the refusal
        pass
    call.ask({"cursor": "fine"})
    with pytest.raises(ContinuationRefused, match="round trip"):
        call.requested()


# ---- a delay before the next call ---------------------------------------------------------


@pytest.mark.parametrize("after_seconds", [0.001, 1, 30.5, 1800, MAX_CONTINUE_AFTER_SECONDS, 3600])
def test_a_delay_is_kept_beside_the_value_in_seconds(after_seconds: float) -> None:
    call = CallContinuation()
    call.ask({"cursor": "a"}, after_seconds)
    assert call.requested() == {"cursor": "a"}
    assert call.after_seconds == float(after_seconds)
    assert type(call.after_seconds) is float


def test_no_delay_is_none() -> None:
    call = CallContinuation()
    call.ask({"cursor": "a"})
    assert call.after_seconds is None
    assert CallContinuation().after_seconds is None


@pytest.mark.parametrize(
    ("after_seconds", "reason"),
    [
        (0, "greater than 0; it is 0"),
        (0.0, "greater than 0; it is 0.0"),
        (-1, "greater than 0; it is -1"),
        (-0.5, "greater than 0"),
        (float("nan"), "finite number of seconds greater than 0; it is nan"),
        (float("inf"), "finite number of seconds greater than 0; it is inf"),
        (float("-inf"), "finite number"),
        (10**400, "finite number"),
        (MAX_CONTINUE_AFTER_SECONDS + 0.5, "at most 3,600; it is 3,600.5"),
        (86_400, "at most 3,600; it is 86,400"),
        (True, "a number of seconds, not bool"),
        (False, "a number of seconds, not bool"),
        ("1800", "a number of seconds, not str"),
        ("30m", "a number of seconds, not str"),
        (Decimal("30"), "a number of seconds, not Decimal"),
        ([30], "a number of seconds, not list"),
    ],
)
def test_a_delay_that_cannot_be_waited_is_refused_when_it_is_given(
    after_seconds: object, reason: str
) -> None:
    call = CallContinuation()
    with pytest.raises(ContinuationRefused, match=reason):
        call.ask({"cursor": "a"}, after_seconds)
    # The refusal is kept: the call fails when it returns, even when its code caught it.
    with pytest.raises(ContinuationRefused, match=reason):
        call.requested()


def test_the_last_call_keeps_its_value_and_its_delay_together() -> None:
    call = CallContinuation()
    call.ask({"cursor": "b"}, 900)
    call.ask({"cursor": "c"}, 30)
    assert (call.requested(), call.after_seconds) == ({"cursor": "c"}, 30.0)
    call.ask({"cursor": "d"})
    assert (call.requested(), call.after_seconds) == ({"cursor": "d"}, None), (
        "a last call without a delay asks for none"
    )
    call.ask({"cursor": "e"}, 60)
    assert (call.requested(), call.after_seconds) == ({"cursor": "e"}, 60.0)


def test_a_refused_delay_fails_the_call_though_a_later_call_was_accepted() -> None:
    call = CallContinuation()
    try:
        call.ask({"cursor": "a"}, -1)
    except ContinuationRefused:
        pass  # the author's code swallowing the refusal
    call.ask({"cursor": "b"}, 60)
    with pytest.raises(ContinuationRefused, match="greater than 0; it is -1"):
        call.requested()


def test_a_bad_value_is_refused_whatever_delay_it_comes_with() -> None:
    call = CallContinuation()
    with pytest.raises(ContinuationRefused, match="None would mean the call is the last"):
        call.ask(None, 60)
    with pytest.raises(ContinuationRefused, match="round trip"):
        CallContinuation().ask(("a",), 60)


@pytest.mark.parametrize("concept", ["model", "check", "destination"])
def test_only_an_ingestion_may_ask_for_a_delay(concept: str) -> None:
    call = CallContinuation.for_call(concept)
    with pytest.raises(ContinuationRefused, match=f"a {concept} cannot continue"):
        call.ask({"cursor": "a"}, 60)


def test_a_context_hands_the_delay_to_its_call_and_takes_it_by_name_only() -> None:
    class StandIn(Continuable):
        def __init__(self, call: CallContinuation | None) -> None:
            self.call = call

        def _call_continuation(self) -> CallContinuation | None:
            return self.call

    call = CallContinuation()
    StandIn(call).continue_with({"cursor": "b"}, after_seconds=120)
    assert (call.requested(), call.after_seconds) == ({"cursor": "b"}, 120.0)
    with pytest.raises(TypeError):
        StandIn(call).continue_with({"cursor": "b"}, 120)  # type: ignore[misc]
    with pytest.raises(ContinuationRefused, match="needs the SegmentStream engine"):
        StandIn(None).continue_with({"cursor": "b"}, after_seconds=120)


@pytest.mark.parametrize("concept", ["model", "check", "destination"])
def test_only_an_ingestion_may_continue(concept: str) -> None:
    call = CallContinuation.for_call(concept)
    with pytest.raises(ContinuationRefused, match=f"a {concept} cannot continue"):
        call.ask({"cursor": "a"})
    assert call.asked
    with pytest.raises(ContinuationRefused):
        call.requested()
    with pytest.raises(ValueError, match="Only an ingestion"):
        CallContinuation.for_call(concept, {"cursor": "a"})
    assert CallContinuation.for_call("ingestion", {"cursor": "a"}).carried == {"cursor": "a"}


def test_an_ingestion_that_returned_a_table_cannot_continue() -> None:
    call = CallContinuation.for_call("ingestion")
    call.ask({"cursor": "a"})
    with pytest.raises(ContinuationRefused, match="returns a table cannot continue"):
        call.requested(returned_rows=False)
    assert CallContinuation().requested(returned_rows=False) is None


def test_a_context_continues_through_the_call_it_hands_out() -> None:
    class StandIn(Continuable):
        def __init__(self, call: CallContinuation | None) -> None:
            self.call = call

        def _call_continuation(self) -> CallContinuation | None:
            return self.call

    call = CallContinuation({"cursor": "a"})
    context = StandIn(call)
    assert context.continuation == {"cursor": "a"}
    context.continue_with({"cursor": "b"})
    assert call.requested() == {"cursor": "b"}
    with pytest.raises(ContinuationRefused, match="needs the SegmentStream engine"):
        StandIn(None).continue_with({"cursor": "b"})
    assert StandIn(None).continuation is None


def test_on_dagster_an_ingestion_sees_no_continuation_and_cannot_ask(local_warehouse) -> None:  # noqa: F811
    seen: list[object] = []

    @s.ingestion(tier=s.Tier.Bronze, partitioning=U, schema={"id": "int64"})
    def orders(context: s.Context) -> Iterator[s.IngestionRow]:
        seen.append((context.continuation, isinstance(context, dg.AssetExecutionContext)))
        assert isinstance(context, s.Context)
        yield {"id": 1}

    @s.ingestion(tier=s.Tier.Bronze, partitioning=U, schema={"id": "int64"})
    def pages(context: dg.AssetExecutionContext) -> Iterator[s.IngestionRow]:
        yield {"id": 1}
        context.continue_with({"cursor": "next"})  # type: ignore[attr-defined]

    defs = s.definitions(
        assets=[orders, pages],
        warehouse=warehouse(),
        jobs=[s.job("orders", assets=[orders]), s.job("pages", assets=[pages])],
        engine=s.Engine.Dagster,
    )
    assert defs.resolve_job_def("orders").execute_in_process().success
    assert seen == [(None, True)]
    assert local_warehouse.connection.execute('SELECT * FROM "bronze__orders"').fetchall() == [(1,)]

    result = defs.resolve_job_def("pages").execute_in_process(raise_on_error=False)
    assert not result.success
    error = result.failure_data_for_node("bronze__pages").error.to_string()
    assert "ContinuationRefused" in error and "needs the SegmentStream engine" in error


def test_dagster_direct_invocation_contexts_gain_the_members_and_keep_their_own() -> None:
    context = dg.build_asset_context()
    kind = type(context)
    assert with_continuation(context) is context
    assert isinstance(context, s.Context) and isinstance(context, kind)
    assert context.continuation is None
    with pytest.raises(ContinuationRefused, match="needs the SegmentStream engine"):
        context.continue_with({"cursor": "a"})
    with pytest.raises(ContinuationRefused, match="needs the SegmentStream engine"):
        context.continue_with({"cursor": "a"}, after_seconds=60)
    assert type(with_continuation(dg.build_asset_context())) is type(context), "made once"


def test_s_context_is_accepted_where_dagsters_context_is() -> None:
    @s.ingestion(tier=s.Tier.Bronze, partitioning=U, schema={"id": "int64"})
    def orders(context: s.Context) -> Iterator[s.IngestionRow]:
        yield {"id": 1}

    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"id": "int64"})
    def report(orders, context: s.Context):  # type: ignore[no-untyped-def]
        return orders

    s.validate(s.definitions(assets=[orders, report]))


def test_s_context_stays_the_annotation_dagster_accepts_on_a_native_asset() -> None:
    @dg.asset
    def native(context: s.Context) -> int:
        return len(context.run_id)

    assert s.Context is dg.AssetExecutionContext
    assert dg.materialize([native]).success
