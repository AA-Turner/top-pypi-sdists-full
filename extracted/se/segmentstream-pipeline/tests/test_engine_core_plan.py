"""The planner: selections, chunking, edges, unselected upstreams, limits and splitting."""

from datetime import UTC, date, datetime

import pytest

from segmentstream.engine.core import (
    Asset,
    Backfill,
    Check,
    DailyCalendar,
    DictIndex,
    Edge,
    Graph,
    Plan,
    PlanError,
    PlanStep,
    RetryPolicy,
    Selection,
    plan,
    split,
)

NOW = datetime(2026, 1, 20, 9, 0, tzinfo=UTC)
CALENDAR = DailyCalendar(date(2026, 1, 1))


def unpartitioned(key, deps=(), kind="model", **options):
    return Asset(key, kind, tuple(deps), **options)


def daily(key, deps=(), *, batch=1, all_partitions=(), calendar=CALENDAR, kind="model", **options):
    return Asset(
        key, kind, tuple(deps), frozenset(all_partitions), calendar, Backfill(batch), **options
    )


def graph(*assets, checks=()):
    return Graph({asset.key: asset for asset in assets}, tuple(checks))


def ids(result):
    return [step.id for step in result.steps]


# raw -> process -> report, raw -> audit
PLAIN = graph(
    unpartitioned("report", ["process"]),
    unpartitioned("process", ["raw"]),
    unpartitioned("raw", kind="ingestion", retry=RetryPolicy(0)),
    unpartitioned("audit", ["raw"]),
)


def test_unpartitioned_selection_builds_a_sorted_dag():
    result = plan(PLAIN, Selection(("report", "audit", "report", "process", "raw")), now=NOW)
    assert ids(result) == ["audit", "process", "raw", "report"]
    assert result.edges == (Edge("process", "report"), Edge("raw", "audit"), Edge("raw", "process"))
    assert result.step("raw") == PlanStep("raw", "raw", (), None, RetryPolicy(0), None)
    assert result.step("report").retry == RetryPolicy()
    assert result.upstream("report") == ("process",)
    assert result.downstream("raw") == ("audit", "process")
    assert plan(PLAIN, Selection(("process", "raw", "audit", "report")), now=NOW) == result


def test_unselected_upstream_needs_the_index():
    with pytest.raises(PlanError) as error:
        plan(PLAIN, Selection(("report",)), now=NOW)
    assert error.value.code == "unselected_upstream"
    assert error.value.asset == "report"
    result = plan(PLAIN, Selection(("report",)), now=NOW, index=DictIndex(frozenset({"process"})))
    assert ids(result) == ["report"]
    assert result.edges == ()


def test_daily_chunking_follows_the_backfill_policy():
    g = graph(
        daily("bronze/x", kind="ingestion"),
        daily("silver/x", ["bronze/x"], batch=7),
        daily("gold/x", ["silver/x"], batch=None),
    )
    selection = Selection(("bronze/x", "silver/x", "gold/x"), date(2026, 1, 1), date(2026, 1, 31))
    result = plan(g, selection, now=NOW)
    bronze = [step for step in result.steps if step.asset == "bronze/x"]
    silver = [step for step in result.steps if step.asset == "silver/x"]
    gold = [step for step in result.steps if step.asset == "gold/x"]
    # Only 2026-01-01 to 2026-01-19 are complete at NOW.
    assert len(bronze) == 19 and all(len(step.keys) == 1 for step in bronze)
    assert [step.keys for step in silver] == [
        tuple(f"2026-01-{day:02d}" for day in range(1, 8)),
        tuple(f"2026-01-{day:02d}" for day in range(8, 15)),
        tuple(f"2026-01-{day:02d}" for day in range(15, 20)),
    ]
    assert silver[0].id == "silver/x@2026-01-01..2026-01-07"
    assert gold == [
        PlanStep(
            "gold/x@2026-01-01..2026-01-19",
            "gold/x",
            tuple(f"2026-01-{day:02d}" for day in range(1, 20)),
        )
    ]
    # Ordering is per asset: every silver batch waits for the whole bronze node, and gold waits
    # for every silver batch. Partitioning stays inside each node.
    assert result.edges == (Edge("bronze/x", "silver/x"), Edge("silver/x", "gold/x"))
    assert result.upstream(silver[1].id) == tuple(step.id for step in bronze)
    assert result.upstream(gold[0].id) == tuple(step.id for step in silver)
    assert result.downstream("bronze/x@2026-01-15") == tuple(step.id for step in silver)
    assert result.upstream(bronze[0].id) == ()
    assert result.downstream(gold[0].id) == ()


def test_all_partition_and_table_dependencies_fan_in():
    g = graph(
        daily("bronze/x", kind="ingestion"),
        unpartitioned("bronze/dim", kind="ingestion"),
        Asset("gold/total", "model", ("bronze/x", "bronze/dim"), frozenset({"bronze/x"})),
        daily("gold/daily", ["bronze/x", "bronze/dim"], all_partitions=["bronze/x"]),
    )
    with pytest.raises(PlanError) as error:
        plan(g, Selection(("bronze/x", "gold/total"), date(2026, 1, 1), date(2026, 1, 3)), now=NOW)
    assert error.value.code == "unselected_upstream"
    result = plan(
        g,
        Selection(("bronze/x", "bronze/dim", "gold/daily"), date(2026, 1, 1), date(2026, 1, 3)),
        now=NOW,
    )
    for day in ("01", "02", "03"):
        assert result.upstream(f"gold/daily@2026-01-{day}") == (
            "bronze/dim",
            "bronze/x@2026-01-01",
            "bronze/x@2026-01-02",
            "bronze/x@2026-01-03",
        )


def test_daily_asset_reads_unselected_upstream_from_the_index():
    g = graph(daily("bronze/x", kind="ingestion"), daily("silver/x", ["bronze/x"]))
    selection = Selection(("silver/x",), date(2026, 1, 2), date(2026, 1, 4))
    with pytest.raises(PlanError) as error:
        plan(
            g,
            selection,
            now=NOW,
            index=DictIndex(partitions={"bronze/x": frozenset({"2026-01-02"})}),
        )
    assert error.value.keys == ("2026-01-03", "2026-01-04")
    index = DictIndex(
        partitions={"bronze/x": frozenset({"2026-01-02", "2026-01-03", "2026-01-04"})}
    )
    assert ids(plan(g, selection, now=NOW, index=index)) == [
        "silver/x@2026-01-02",
        "silver/x@2026-01-03",
        "silver/x@2026-01-04",
    ]


def test_checks_follow_their_asset_step():
    g = graph(
        daily("silver/x"),
        Asset("gold/y", "model", ("silver/x",), frozenset({"silver/x"})),
        checks=[Check("silver/x", "fresh"), Check("gold/y", "non_empty")],
    )
    result = plan(g, Selection(("silver/x", "gold/y"), date(2026, 1, 1), date(2026, 1, 2)), now=NOW)
    assert ids(result) == sorted(
        [
            "gold/y",
            "gold/y:check:non_empty",
            "silver/x@2026-01-01",
            "silver/x:check:fresh@2026-01-01",
            "silver/x@2026-01-02",
            "silver/x:check:fresh@2026-01-02",
        ]
    )
    assert result.upstream("silver/x:check:fresh@2026-01-02") == ("silver/x@2026-01-02",)
    assert result.upstream("gold/y") == ("silver/x@2026-01-01", "silver/x@2026-01-02")
    assert result.step("gold/y:check:non_empty").check == "non_empty"
    assert result.downstream("silver/x@2026-01-01") == ("gold/y", "silver/x:check:fresh@2026-01-01")
    assert result.downstream("silver/x:check:fresh@2026-01-01") == ()
    assert result.edges == (Edge("silver/x", "gold/y"),)
    without = plan(
        g, Selection(("silver/x",), date(2026, 1, 1), date(2026, 1, 1), checks=False), now=NOW
    )
    assert ids(without) == ["silver/x@2026-01-01"]


@pytest.mark.parametrize(
    ("selection", "code"),
    [
        (Selection(()), "empty_selection"),
        (Selection(("nope",)), "unknown_asset"),
        (Selection(("bronze/orders",)), "not_executable"),
        (Selection(("silver/x",)), "range_required"),
        (Selection(("raw",), date(2026, 1, 1), date(2026, 1, 2)), "range_not_applicable"),
        (Selection(("silver/x",), date(2025, 1, 1), date(2025, 12, 31)), "no_partitions"),
        (Selection(("silver/x",), date(2026, 1, 25), date(2026, 1, 31)), "no_partitions"),
        (
            Selection(("silver/x", "silver/london"), date(2026, 1, 1), date(2026, 1, 2)),
            "incompatible_calendars",
        ),
    ],
)
def test_planner_rejects(selection, code):
    g = graph(
        unpartitioned("raw", kind="ingestion"),
        daily("silver/x"),
        daily("silver/london", calendar=DailyCalendar(date(2026, 1, 1), timezone="Europe/London")),
        Asset("bronze/orders", "external_table"),
    )
    with pytest.raises(PlanError) as error:
        plan(g, selection, now=NOW)
    assert error.value.code == code


def test_too_large_and_split():
    g = graph(daily("bronze/x", kind="ingestion"), daily("silver/x", ["bronze/x"]))
    selection = Selection(("bronze/x", "silver/x"), date(2026, 1, 1), date(2026, 1, 19))
    with pytest.raises(PlanError) as error:
        plan(g, selection, now=NOW, max_steps=10)
    assert error.value.code == "too_large"
    parts = split(g, selection, now=NOW, max_steps=10)
    assert [(part.start, part.end) for part in parts] == [
        (date(2026, 1, 1), date(2026, 1, 5)),
        (date(2026, 1, 6), date(2026, 1, 10)),
        (date(2026, 1, 11), date(2026, 1, 15)),
        (date(2026, 1, 16), date(2026, 1, 19)),
    ]
    assert all(len(plan(g, part, now=NOW, max_steps=10).steps) <= 10 for part in parts)
    assert split(g, selection, now=NOW) == (selection,)
    with pytest.raises(PlanError) as error:
        split(
            g,
            Selection(("bronze/x", "silver/x"), date(2026, 1, 1), date(2026, 1, 1)),
            now=NOW,
            max_steps=1,
        )
    assert error.value.code == "too_large"
    with pytest.raises(PlanError) as error:
        split(
            graph(unpartitioned("a"), unpartitioned("b")),
            Selection(("a", "b")),
            now=NOW,
            max_steps=1,
        )
    assert error.value.code == "too_large"


def test_plan_roundtrips_and_checks_itself():
    result = plan(
        PLAIN,
        Selection(("report", "audit")),
        now=NOW,
        index=DictIndex(frozenset({"process", "raw"})),
    )
    assert Plan.from_dict(result.to_dict()) == result
    for bad in (
        {"steps": [], "edges": []},
        {"steps": [{"id": "a", "asset": "a"}, {"id": "a", "asset": "a"}], "edges": []},
        {"steps": [{"id": "a", "asset": "a"}], "edges": [{"src": "a", "dst": "zz"}]},
        {"steps": [{"id": "b", "asset": "b"}, {"id": "a", "asset": "a"}], "edges": []},
        {
            "steps": [{"id": "a", "asset": "a"}, {"id": "b", "asset": "b"}],
            "edges": [{"src": "a", "dst": "b"}, {"src": "b", "dst": "a"}],
        },
        {"steps": "a", "edges": []},
        {"steps": [{"id": 1, "asset": "a"}], "edges": []},
        {"steps": [{"id": "a:check:c", "asset": "a", "check": "c"}], "edges": []},
    ):
        with pytest.raises(PlanError):
            Plan.from_dict(bad)


def test_selection_validation():
    with pytest.raises(ValueError):
        Selection(("a",), date(2026, 1, 2), date(2026, 1, 1))
    with pytest.raises(ValueError):
        Selection(("a",), date(2026, 1, 2))
    with pytest.raises(ValueError):
        Selection(["a"])


def test_a_then_b_then_c_with_partitioning_inside_b():
    """A -> B -> C runs node by node; B's days are B's business."""
    g = graph(
        unpartitioned("a", kind="ingestion"),
        Asset("b", "model", ("a",), calendar=CALENDAR, backfill=Backfill(1)),
        Asset("c", "model", ("b",), frozenset({"b"})),
    )
    result = plan(g, Selection(("a", "b", "c"), date(2026, 1, 1), date(2026, 1, 3)), now=NOW)
    b_steps = ("b@2026-01-01", "b@2026-01-02", "b@2026-01-03")
    assert ids(result) == ["a", *b_steps, "c"]
    assert result.edges == (Edge("a", "b"), Edge("b", "c"))
    assert result.upstream("a") == ()
    assert all(result.upstream(step) == ("a",) for step in b_steps)
    assert result.downstream("a") == b_steps
    assert result.upstream("c") == b_steps
    assert all(result.downstream(step) == ("c",) for step in b_steps)
