"""Dependencies that allow failure: the planner's edges and the run's ready rule."""

from datetime import UTC, date, datetime

import pytest
from test_engine_core_run import RUN, Host, att, secs

from segmentstream.engine.core import (
    Asset,
    Backfill,
    CancelRequested,
    DailyCalendar,
    DictIndex,
    Edge,
    Graph,
    Plan,
    PlanError,
    RetryPolicy,
    Run,
    RunCreated,
    RunState,
    Selection,
    StepFailed,
    StepGaveUp,
    StepReady,
    StepState,
    event_from_dict,
    event_to_dict,
    plan,
    upstream_reads,
)

NOW = datetime(2026, 1, 20, 9, 0, tzinfo=UTC)
CALENDAR = DailyCalendar(date(2026, 1, 1))
#: Everything the planner may ask about, held.
BUILT = DictIndex(
    frozenset({"bronze/ads", "bronze/orders", "silver/spend"}),
    {"bronze/ads": frozenset({"2026-01-01", "2026-01-02", "2026-01-03"})},
)


def asset(key, deps=(), *, tolerate=(), order_only=(), retries=0, **options):
    return Asset(
        key,
        "model",
        tuple(deps),
        retry=RetryPolicy(retries),
        allow_failure=frozenset(tolerate),
        order_only=frozenset(order_only),
        **options,
    )


def graph(*assets):
    return Graph({item.key: item for item in assets})


def planned(*assets, index=BUILT, **selection):
    g = graph(*assets)
    return plan(g, Selection(tuple(g.assets), **selection), now=NOW, index=index)


# ---- the planner -------------------------------------------------------------------------------


def test_an_input_that_allows_failure_is_a_tolerant_edge_once_it_was_built():
    assets = (
        asset("bronze/ads"),
        asset("bronze/orders"),
        asset("gold/report", ["bronze/ads", "bronze/orders"], tolerate=["bronze/ads"]),
    )
    result = planned(*assets)
    assert result.edges == (
        Edge("bronze/ads", "gold/report", allow_failure=True),
        Edge("bronze/orders", "gold/report"),
    )
    assert result.tolerant
    assert result.tolerated("gold/report") == frozenset({"bronze/ads"})
    assert result.upstream("gold/report") == ("bronze/ads", "bronze/orders")
    # Never built: the reader would read a table that does not exist, so the edge is hard.
    never = planned(*assets, index=DictIndex(frozenset({"bronze/orders"})))
    assert never.edges == (Edge("bronze/ads", "gold/report"), Edge("bronze/orders", "gold/report"))
    assert not never.tolerant
    assert never.tolerated("gold/report") == frozenset()


def test_an_order_only_dependency_allows_failure_whatever_the_index_holds():
    result = planned(
        asset("bronze/ads"),
        asset("bronze/orders", ["bronze/ads"], tolerate=["bronze/ads"], order_only=["bronze/ads"]),
        index=DictIndex(),
    )
    assert result.edges == (Edge("bronze/ads", "bronze/orders", allow_failure=True),)


def test_a_same_day_input_allows_failure_only_when_every_day_it_reads_was_built():
    ads = Asset("bronze/ads", "ingestion", calendar=CALENDAR)
    spend = Asset(
        "silver/spend",
        "model",
        ("bronze/ads",),
        calendar=CALENDAR,
        backfill=Backfill(1),
        allow_failure=frozenset({"bronze/ads"}),
    )
    held = planned(ads, spend, start=date(2026, 1, 1), end=date(2026, 1, 3))
    assert held.edges == (Edge("bronze/ads", "silver/spend", allow_failure=True),)
    # One day of the range was never built: the edge is hard for the whole run.
    missing = planned(ads, spend, start=date(2026, 1, 2), end=date(2026, 1, 4))
    assert missing.edges == (Edge("bronze/ads", "silver/spend"),)


def test_an_all_partitions_input_asks_whether_the_table_was_built():
    ads = Asset("bronze/ads", "ingestion", calendar=CALENDAR)
    total = asset(
        "gold/total",
        ["bronze/ads"],
        tolerate=["bronze/ads"],
        all_partition_deps=frozenset({"bronze/ads"}),
    )
    assert planned(ads, total, start=date(2026, 1, 5), end=date(2026, 1, 6)).edges == (
        Edge("bronze/ads", "gold/total", allow_failure=True),
    )
    assert planned(
        ads, total, index=DictIndex(), start=date(2026, 1, 5), end=date(2026, 1, 6)
    ).edges == (Edge("bronze/ads", "gold/total"),)


def test_the_index_is_asked_about_tolerated_inputs_only():
    g = graph(
        asset("bronze/ads"),
        asset("bronze/clicks"),
        asset("bronze/orders"),
        asset(
            "gold/report",
            ["bronze/ads", "bronze/clicks", "bronze/orders"],
            tolerate=["bronze/ads", "bronze/clicks"],
            order_only=["bronze/clicks"],
        ),
    )
    selection = Selection(("bronze/ads", "bronze/clicks", "bronze/orders", "gold/report"))
    assert upstream_reads(g, selection) == ("bronze/ads",)
    # An unselected upstream is consulted as before, tolerated or not.
    assert upstream_reads(g, Selection(("gold/report",))) == (
        "bronze/ads",
        "bronze/clicks",
        "bronze/orders",
    )


def test_an_unselected_upstream_that_allows_failure_still_needs_the_index():
    g = graph(asset("bronze/ads"), asset("gold/report", ["bronze/ads"], tolerate=["bronze/ads"]))
    with pytest.raises(PlanError) as error:
        plan(g, Selection(("gold/report",)), now=NOW)
    assert error.value.code == "unselected_upstream"


def test_plans_keep_the_flag_and_read_older_plans_as_hard():
    result = planned(
        asset("bronze/ads"), asset("gold/report", ["bronze/ads"], tolerate=["bronze/ads"])
    )
    value = result.to_dict()
    assert value["edges"] == [{"src": "bronze/ads", "dst": "gold/report", "allowFailure": True}]
    assert Plan.from_dict(value) == result
    # A plan recorded before the flag existed carries none: its edges are hard.
    older = {**value, "edges": [{"src": "bronze/ads", "dst": "gold/report"}]}
    assert Plan.from_dict(older).edges == (Edge("bronze/ads", "gold/report"),)
    assert not Plan.from_dict(older).tolerant
    for edges in (
        [{"src": "bronze/ads", "dst": "gold/report", "allowFailure": "yes"}],
        [
            {"src": "bronze/ads", "dst": "gold/report"},
            {"src": "bronze/ads", "dst": "gold/report", "allowFailure": True},
        ],
    ):
        with pytest.raises(PlanError) as error:
            Plan.from_dict({**value, "edges": edges})
        assert error.value.code == "malformed"


def test_the_graph_refuses_qualifiers_on_assets_it_does_not_depend_on():
    for options in ({"tolerate": ["bronze/x"]}, {"order_only": ["bronze/x"]}):
        with pytest.raises(ValueError, match="not a dependency"):
            graph(asset("bronze/x"), asset("gold/y", **options)).validate()


# ---- the run -----------------------------------------------------------------------------------


def report_plan(*, hard=("orders",), retries=0):
    """``report`` reads ``ads`` allowing its failure, and needs every key of ``hard``."""
    return planned(
        asset("ads", retries=retries),
        *(asset(key) for key in hard),
        asset("report", ["ads", *hard], tolerate=["ads"]),
        index=DictIndex(frozenset({"ads", *hard})),
    )


def finish(host, step, n=1, at=1):
    host.start(step, n, secs(at)).succeed(step, n, secs(at + 1))


def test_a_failed_upstream_lets_the_reader_run_and_the_run_still_fails():
    host = Host(report_plan())
    assert host.run.ready() == ["ads", "orders"]
    finish(host, "orders")
    assert host.run.step("report").state == StepState.PENDING
    host.start("ads", 1, secs(3)).fail("ads", 1, False, secs(4))
    assert host.emitted == [StepGaveUp(att("ads", 1), secs(4)), StepReady("report")]
    assert host.run.ready() == ["report"]
    assert host.run.state == RunState.RUNNING
    finish(host, "report", at=5)
    assert host.run.state == RunState.FAILED
    assert host.run.step("report").state == StepState.SUCCEEDED
    # The log replays to the same run, and so does its snapshot with no tail.
    assert Run.replay(RUN, host.log) == host.run
    assert Run.resume(RUN, host.log[0], host.run.snapshot(), []) == host.run


def test_the_reader_waits_while_the_upstream_retries_and_runs_once_it_gave_up():
    host = Host(report_plan(retries=1))
    finish(host, "orders")
    host.start("ads", 1, secs(3)).fail("ads", 1, True, secs(4))
    assert host.run.step("ads").state == StepState.RETRYING
    assert host.run.step("report").state == StepState.PENDING
    (ready,) = host.wake(secs(3600))
    assert ready == StepReady("ads")
    assert host.run.step("report").state == StepState.PENDING
    host.start("ads", 2, secs(3601)).fail("ads", 2, True, secs(3602))
    assert host.run.step("ads").state == StepState.FAILED
    assert host.run.ready() == ["report"]
    finish(host, "report", at=3603)
    assert host.run.state == RunState.FAILED
    assert Run.replay(RUN, host.log) == host.run


def test_a_hard_upstream_still_has_to_succeed():
    host = Host(report_plan())
    host.start("ads", 1, secs(1)).fail("ads", 1, False, secs(2))
    # ads ended, but orders, a hard upstream, has not succeeded yet.
    assert host.run.step("report").state == StepState.PENDING
    host.start("orders", 1, secs(3)).fail("orders", 1, False, secs(4))
    assert host.run.step("report").state == StepState.PENDING
    assert host.run.state == RunState.FAILED
    assert host.run.ready() == []


def test_a_reader_whose_hard_upstream_succeeds_last_runs_then():
    host = Host(report_plan())
    host.start("ads", 1, secs(1)).fail("ads", 1, False, secs(2))
    host.start("orders", 1, secs(3)).succeed("orders", 1, secs(4))
    assert host.emitted[0] == StepReady("report")
    assert host.run.ready() == ["report"]


def test_an_upstream_left_unable_to_start_has_ended_however_far_back_the_failure_was():
    # raw -> clean -> ads (hard) ; report allows the failure of ads ; total needs report.
    host = Host(
        planned(
            asset("raw"),
            asset("clean", ["raw"]),
            asset("ads", ["clean"]),
            asset("report", ["ads"], tolerate=["ads"]),
            asset("total", ["report"]),
            index=DictIndex(frozenset({"ads"})),
        )
    )
    host.start("raw", 1, secs(1)).fail("raw", 1, False, secs(2))
    assert host.emitted == [StepGaveUp(att("raw", 1), secs(2)), StepReady("report")]
    assert [host.run.step(key).state for key in ("clean", "ads", "report", "total")] == [
        StepState.PENDING,
        StepState.PENDING,
        StepState.READY,
        StepState.PENDING,
    ]
    finish(host, "report", at=3)
    finish(host, "total", at=5)
    assert host.run.state == RunState.FAILED
    assert Run.replay(RUN, host.log) == host.run


def test_a_reader_of_several_chunks_waits_for_each_of_them_to_end():
    ads = Asset("ads", "ingestion", calendar=CALENDAR, retry=RetryPolicy(0))
    spend = Asset(
        "spend",
        "model",
        ("ads",),
        calendar=CALENDAR,
        backfill=Backfill(None),
        allow_failure=frozenset({"ads"}),
    )
    host = Host(
        planned(
            ads,
            spend,
            index=DictIndex(partitions={"ads": frozenset({"2026-01-01", "2026-01-02"})}),
            start=date(2026, 1, 1),
            end=date(2026, 1, 2),
        )
    )
    assert host.run.ready() == ["ads@2026-01-01", "ads@2026-01-02"]
    host.start("ads@2026-01-01", 1, secs(1)).fail("ads@2026-01-01", 1, False, secs(2))
    assert host.run.step("spend@2026-01-01..2026-01-02").state == StepState.PENDING
    finish(host, "ads@2026-01-02", at=3)
    assert host.run.ready() == ["spend@2026-01-01..2026-01-02"]


def test_a_reader_of_chunks_is_released_once_after_one_failed_and_another_retried():
    ads = Asset("ads", "ingestion", calendar=CALENDAR, retry=RetryPolicy(1))
    spend = Asset(
        "spend",
        "model",
        ("ads",),
        calendar=CALENDAR,
        backfill=Backfill(None),
        allow_failure=frozenset({"ads"}),
    )
    host = Host(
        planned(
            ads,
            spend,
            index=DictIndex(partitions={"ads": frozenset({"2026-01-01", "2026-01-02"})}),
            start=date(2026, 1, 1),
            end=date(2026, 1, 2),
        )
    )
    reader = "spend@2026-01-01..2026-01-02"
    released = []

    def step(event):
        host.ingest(event)
        released.extend(e for e in host.emitted if e == StepReady(reader))

    # One chunk fails for good while the other is waiting for its retry.
    step(StepFailed(att("ads@2026-01-02", 1), "boom", True, secs(1)))
    assert host.run.step("ads@2026-01-02").state == StepState.RETRYING
    step(StepFailed(att("ads@2026-01-01", 1), "boom", False, secs(2)))
    assert host.run.step("ads@2026-01-01").state == StepState.FAILED
    assert host.run.step(reader).state == StepState.PENDING
    # The retried chunk gives up too: only now have both ended.
    for event in host.run.due(secs(3600)):
        step(event)
    assert host.run.step(reader).state == StepState.PENDING
    step(StepFailed(att("ads@2026-01-02", 2), "boom", True, secs(3601)))
    assert host.run.step("ads@2026-01-02").state == StepState.FAILED
    assert released == [StepReady(reader)]
    assert host.run.ready() == [reader]
    finish(host, reader, at=3602)
    assert host.run.state == RunState.FAILED
    assert Run.replay(RUN, host.log) == host.run
    assert Run.resume(RUN, host.log[0], host.run.snapshot(), []) == host.run


def test_a_cancelling_run_starts_no_reader():
    host = Host(report_plan())
    finish(host, "orders")
    host.start("ads", 1, secs(3)).ingest(CancelRequested(secs(4)))
    assert host.run.step("report").state == StepState.CANCELLED
    host.fail("ads", 1, False, secs(5))
    assert host.run.ready() == []
    assert host.run.state == RunState.CANCELLED


def test_a_step_stopped_by_the_cancellation_releases_nothing():
    host = Host(report_plan())
    host.start("ads", 1, secs(1)).start("orders", 1, secs(1))
    host.ingest(CancelRequested(secs(2)))
    host.ingest(StepFailed(att("ads", 1), "attempt cancelled", False, secs(3), cancelled=True))
    host.succeed("orders", 1, secs(4))
    assert host.run.step("report").state == StepState.CANCELLED
    assert host.run.state == RunState.CANCELLED


def test_a_ready_event_for_a_reader_follows_the_same_rule():
    host = Host(report_plan())
    refused = host.run.apply(StepReady("report"))
    assert refused[0].rejection.reason == "invalid_transition"
    finish(host, "orders")
    host.start("ads", 1, secs(3)).fail("ads", 1, False, secs(4))
    assert host.run.apply(StepReady("report")) == []


def test_a_plan_without_tolerant_edges_skips_what_follows_a_failure():
    host = Host(
        planned(asset("ads"), asset("report", ["ads"]), index=DictIndex(frozenset({"ads"})))
    )
    host.start("ads", 1, secs(1)).fail("ads", 1, False, secs(2))
    assert host.emitted[0] == StepGaveUp(att("ads", 1), secs(2))
    assert host.run.step("report").state == StepState.PENDING
    assert host.run.state == RunState.FAILED


def test_the_logged_plan_carries_the_edge_through_serialization():
    host = Host(report_plan())
    created = event_from_dict(event_to_dict(host.log[0]))
    assert isinstance(created, RunCreated)
    assert created.plan.tolerated("report") == frozenset({"ads"})
    log = [event_from_dict(event_to_dict(event)) for event in host.log]
    assert Run.replay(RUN, log) == host.run
