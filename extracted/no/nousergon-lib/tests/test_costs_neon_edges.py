"""Edge cases for the Neon usage and controls check. All ids, names and figures are invented."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest

from nousergon_lib.costs import neon
from tests.test_costs_neon import (
    DAY,
    NOW,
    PERIOD,
    A,
    FakeNeon,
    FakeS3,
    config,
    healthy_history,
    project,
    run,
)


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch) -> tuple[FakeNeon, FakeS3]:
    fake = FakeNeon()
    monkeypatch.setattr(neon, "request_with_retry", fake)
    return fake, FakeS3()


def _period(start: str, metrics: list[tuple[str, float]]) -> dict[str, Any]:
    return {
        "period_start": start,
        "consumption": [{"metrics": [{"metric_name": name, "value": value} for name, value in metrics]}],
    }


def _previous_for(entry: dict[str, Any], checked_at: datetime = NOW) -> neon._Previous:
    return neon._Previous.model_validate({"checked_at": checked_at, "projects": {A: entry}})


@pytest.mark.parametrize(
    "now, expected_end",
    [
        (datetime(2026, 12, 31, 23, 30, tzinfo=timezone.utc), datetime(2027, 1, 1, tzinfo=timezone.utc)),
        (datetime(2026, 11, 30, 23, 30, tzinfo=timezone.utc), datetime(2026, 12, 1, tzinfo=timezone.utc)),
    ],
)
def test_billing_month_ends_on_the_first_of_the_next_month(now: datetime, expected_end: datetime) -> None:
    start, end = neon.billing_month(now)
    assert start == now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    assert end == expected_end


def test_consumption_before_dawn_on_the_first_asks_for_no_window(world: tuple[FakeNeon, FakeS3]) -> None:
    fake, _ = world
    now = datetime(2031, 3, 1, 0, 30, tzinfo=timezone.utc)
    assert neon.consumption(neon.Api("example-key"), "org-example-1", now) == {}
    assert fake.calls == []


def test_consumption_on_the_first_asks_only_for_the_hourly_window(world: tuple[FakeNeon, FakeS3]) -> None:
    fake, _ = world
    now = datetime(2031, 3, 1, 5, 30, tzinfo=timezone.utc)
    neon.consumption(neon.Api("example-key"), "org-example-1", now)
    assert fake.calls == [
        (
            "GET",
            "/consumption_history/v2/projects",
            {
                "org_id": "org-example-1",
                "from": "2031-03-01T00:00:00Z",
                "to": "2031-03-01T05:00:00Z",
                "granularity": "hourly",
                "metrics": "compute_unit_seconds,public_network_transfer_bytes,root_branch_bytes_month,child_branch_bytes_month,instant_restore_bytes_month,snapshot_storage_bytes_month",
                "limit": neon.V2_PAGE_LIMIT,
            },
        )
    ]


def test_discover_refuses_a_full_page_and_accepts_one_fewer(world: tuple[FakeNeon, FakeS3]) -> None:
    fake, _ = world
    api = neon.Api("example-key")
    fake.projects = {f"p-{index}": {} for index in range(neon.PAGE_LIMIT)}
    with pytest.raises(neon.NeonError, match="full page"):
        neon.discover(api, "org-example-1")
    fake.projects.popitem()
    assert neon.discover(api, "org-example-1") == [f"p-{index}" for index in range(neon.PAGE_LIMIT - 1)]


def test_discover_refuses_an_organisation_without_a_project(world: tuple[FakeNeon, FakeS3]) -> None:
    fake, _ = world
    fake.projects = {}
    with pytest.raises(neon.NeonError, match="no project"):
        neon.discover(neon.Api("example-key"), "org-example-1")


def test_consumption_refuses_a_full_page_and_accepts_one_fewer(world: tuple[FakeNeon, FakeS3]) -> None:
    fake, _ = world
    api = neon.Api("example-key")
    fake.v2 = {f"p-{index}": (3600.0, 1e9) for index in range(neon.V2_PAGE_LIMIT)}
    with pytest.raises(neon.NeonError, match="full page"):
        neon.consumption(api, "org-example-1", NOW)
    fake.v2 = {f"p-{index}": (3600.0, 1e9) for index in range(neon.V2_PAGE_LIMIT - 1)}
    usage = neon.consumption(api, "org-example-1", NOW)
    assert len(usage) == neon.V2_PAGE_LIMIT - 1


def test_an_unknown_metric_name_is_left_out(world: tuple[FakeNeon, FakeS3]) -> None:
    fake, _ = world
    fake.v2 = {}
    fake.v2_periods = {
        A: [
            _period(
                PERIOD,
                [
                    ("compute_unit_seconds", 3600.0),
                    ("public_network_transfer_bytes", 1e9),
                    ("unknown_metric", float("nan")),
                ],
            )
        ]
    }
    now = datetime(2031, 3, 1, 5, 30, tzinfo=timezone.utc)
    usage = neon.consumption(neon.Api("example-key"), "org-example-1", now)
    assert usage[A].compute_unit_seconds == 3600.0
    assert usage[A].public_network_transfer_bytes == 1e9
    assert "unknown_metric" not in usage[A].model_dump()
    assert usage[A].storage_bytes_month() is None


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_a_non_finite_metric_value_is_refused(world: tuple[FakeNeon, FakeS3], value: float) -> None:
    fake, _ = world
    fake.v2 = {}
    fake.v2_periods = {A: [_period(PERIOD, [("compute_unit_seconds", value), ("public_network_transfer_bytes", 1e9)])]}
    now = datetime(2031, 3, 1, 5, 30, tzinfo=timezone.utc)
    with pytest.raises(neon.NeonError, match="not a number"):
        neon.consumption(neon.Api("example-key"), "org-example-1", now)


def test_a_period_start_without_a_time_zone_is_refused(world: tuple[FakeNeon, FakeS3]) -> None:
    fake, _ = world
    fake.v2 = {}
    fake.v2_periods = {A: [_period("2031-03-01T00:00:00", [("compute_unit_seconds", 3600.0)])]}
    now = datetime(2031, 3, 1, 5, 30, tzinfo=timezone.utc)
    with pytest.raises(neon.NeonError, match="time zone"):
        neon.consumption(neon.Api("example-key"), "org-example-1", now)


def test_a_project_without_a_period_has_no_usage(world: tuple[FakeNeon, FakeS3]) -> None:
    fake, _ = world
    fake.v2 = {}
    fake.v2_periods = {A: []}
    assert neon.consumption(neon.Api("example-key"), "org-example-1", NOW) == {}


def test_a_nan_usage_counter_is_unknown_never_ok(world: tuple[FakeNeon, FakeS3]) -> None:
    fake, s3 = world
    healthy_history(s3)
    fake.v2 = {}
    fake.projects[A]["compute_time_seconds"] = float("nan")
    measured = run(world)
    assert measured[f"{A}:compute"].state == "unknown"


def test_awake_from_rejects_a_snapshot_of_another_day() -> None:
    previous = _previous_for(
        {"consumption_period_start": PERIOD, "raw": {"active_time_seconds": 123.0}},
        checked_at=NOW - DAY,
    )
    assert neon.awake_from(previous, A, NOW.date()) is None


@pytest.mark.parametrize("period", [None, ""])
def test_awake_from_needs_a_period(period: str | None) -> None:
    previous = _previous_for({"consumption_period_start": period, "raw": {"active_time_seconds": 123.0}})
    assert neon.awake_from(previous, A, NOW.date()) is None


@pytest.mark.parametrize("raw", [None, {}, {"active_time_seconds": None}])
def test_awake_from_needs_counters(raw: dict[str, Any] | None) -> None:
    previous = _previous_for({"consumption_period_start": PERIOD, "raw": raw})
    assert neon.awake_from(previous, A, NOW.date()) is None


def test_awake_from_rejects_a_nan_counter() -> None:
    previous = _previous_for({"consumption_period_start": PERIOD, "raw": {"active_time_seconds": float("nan")}})
    assert neon.awake_from(previous, A, NOW.date()) is None


def test_frozen_since_ignores_a_snapshot_of_another_day() -> None:
    data = project(A)
    reading = neon.Reading(
        project=neon._Project.model_validate(data),
        endpoints=[neon._Endpoint.model_validate({"id": "ep-1", "current_state": "active"})],
        usage=None,
    )
    previous = _previous_for(
        {
            "consumption_period_start": PERIOD,
            "raw": {name: data[name] for name in neon.FROZEN_COUNTERS},
            "endpoints": {"ep-1": {"current_state": "active"}},
        },
        checked_at=NOW - DAY,
    )
    assert neon.frozen_since(previous, A, NOW.date(), reading, NOW) is None
    assert neon.frozen_since(previous, A, (NOW - DAY).date(), reading, NOW) == (NOW - DAY).isoformat()


def test_awake_share_over_a_new_period_rejects_an_unreadable_start_or_counter() -> None:
    cfg = config()
    before = neon.AwakeReading(
        at=datetime(2031, 3, 31, 12, tzinfo=timezone.utc),
        period="2031-03-01T00:00:00Z",
        seconds=900000.0,
    )

    def share(period: str, seconds: float) -> neon.Share | None:
        after = neon.AwakeReading(
            at=datetime(2031, 4, 1, 12, tzinfo=timezone.utc),
            period=period,
            seconds=seconds,
        )
        return neon.awake_share(before, after, cfg)

    assert share("2031-04-01T00:00:00Z", 0.5 * 12 * 3600) == pytest.approx((0.25, 0.75))
    assert share("2031-03-31T11:59:59Z", 0.0) is None
    assert share("2031-04-01T12:00:00Z", 0.0) is None
    assert share("2031-04-01T12:00:01Z", 0.0) is None
    assert share("2031-04-01T00:00:00Z", 12 * 3600 + 1) is None
    assert share("2031-04-01T00:00:00Z", -1.0) is None


@pytest.mark.parametrize("code, refused", [(401, True), (403, True), (500, False)])
def test_the_api_error_names_a_refused_key_only_for_401_and_403(
    world: tuple[FakeNeon, FakeS3], code: int, refused: bool
) -> None:
    fake, _ = world
    fake.status["/projects"] = code
    with pytest.raises(neon.NeonError) as caught:
        neon.Api("example-key").get("/projects")
    assert ("the key is refused" in str(caught.value)) is refused
