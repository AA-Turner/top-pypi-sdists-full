"""When new work may start, including after a week starts over."""
from datetime import datetime, timedelta, timezone

import pytest

from krepis.gateway_plans import Plan, Record, standing

START = datetime(2030, 1, 7, 4, tzinfo=timezone.utc)
EVEN = Plan(record="s3://example/plan/current.json", percent=98, hours=153)
HALF = EVEN.model_copy(update={"free": 50})


def at(hour: float) -> datetime:
    return START + timedelta(hours=hour)


def seconds(hour: float) -> int:
    return int(at(hour).timestamp())


def record(used: float, hour: float, start: float = 0) -> Record:
    return Record.model_validate({"utc": at(hour), "weekly": {
        "used_percent": used, "week_start": at(start), "resets_at": at(start + 168)}})


def test_even_plan_spends_too_soon_or_past_its_limit() -> None:
    assert standing(EVEN, record(49, 73), None) == (
        {"opens_at": seconds(76.5), "until": seconds(79), "full": False}, None)
    for used in (98, 100):
        assert standing(EVEN, record(used, 165), None) == (
            {"opens_at": seconds(168), "until": seconds(168), "full": True}, None)


def test_a_new_reading_delays_the_end_of_the_free_part() -> None:
    first, moment = standing(HALF, record(50, 24), None)
    assert first["opens_at"] == seconds(24)
    later, kept = standing(HALF, record(62, 30), moment)
    assert later["opens_at"] == seconds(56.25) and kept == moment
    assert standing(HALF, record(62, 31, 1), kept)[1] == moment


def test_a_reset_in_midweek_keeps_the_old_weeks_allowance() -> None:
    _, old = standing(HALF, record(98, 24), None)
    assert old is not None
    free, cleared = standing(HALF, record(49, 40, 36), old)
    assert free["opens_at"] == seconds(36) and cleared is None
    assert standing(HALF, record(49, 40), old)[1] is None
    # Even if no reading saw the drop below free.
    _, new = standing(HALF, record(50, 48, 36), old)
    assert standing(HALF, record(62, 52, 36), new)[0]["opens_at"] == seconds(83.25)


def test_a_late_free_part_runs_the_line_backwards() -> None:
    assert standing(HALF, record(62, 160), None)[0]["opens_at"] == seconds(160)


@pytest.mark.parametrize("change", [{"free": False}, {"free": -1}, {"free": 98}, {"percent": 101}, {"hours": 169}, {"record": "s3://example/"}])
def test_an_impossible_line_or_missing_object_key_is_accepted(change: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        Plan.model_validate(EVEN.model_dump() | change)
