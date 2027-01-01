"""Every reason the SF recovery request path refuses a restart, including the edges of each check."""

from __future__ import annotations

import io
import json
from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta, timezone

import pytest

from nousergon_lib import sf_recovery as sfr
from tests.test_sf_recovery import (
    CLOSED,
    FAILED,
    SM_ARN,
    T0,
    Fake,
    execution,
    go,
    refused_with,
    request,
)


class PagedSFN:
    """A Step Functions client whose list_executions answers in scripted pages."""

    def __init__(
        self,
        pages: Mapping[str | None, Sequence[Sequence[dict[str, object]]]],
        described: Mapping[str, dict[str, object]],
    ) -> None:
        self.pages = {status: list(script) for status, script in pages.items()}
        self.described = dict(described)
        self.calls: list[dict[str, object]] = []
        self.seen: dict[str | None, int] = {}

    def list_executions(self, **kwargs: object) -> dict[str, object]:
        self.calls.append(dict(kwargs))
        status = kwargs.get("statusFilter")
        assert status is None or isinstance(status, str)
        index = self.seen.get(status, 0)
        self.seen[status] = index + 1
        script = self.pages.get(status, [[]])
        if index >= len(script):
            return {"executions": []}
        resp: dict[str, object] = {"executions": list(script[index])}
        if index + 1 < len(script):
            resp["nextToken"] = f"page-{index + 2}"
        return resp

    def describe_execution(self, *, executionArn: str) -> dict[str, object]:
        return self.described[executionArn]


def described_for(*executions: dict[str, object]) -> dict[str, dict[str, object]]:
    return {str(e["executionArn"]): e for e in executions}


def test_newer_run_same_date_only_on_the_second_page_is_found() -> None:
    other_date = execution(FAILED + "-other-date", start=T0 + timedelta(hours=3), run_date="2026-12-24")
    newer_same = execution(FAILED + "-newer", start=T0 + timedelta(hours=1), run_date="2026-12-23")
    sfn = PagedSFN({None: [[other_date], [newer_same]]}, described_for(other_date, newer_same))
    blockers, partial = sfr.newer_or_running_same_run(sfn, SM_ARN, FAILED, T0, "2026-12-23")
    assert partial is None
    assert [b["execution_arn"] for b in blockers] == [FAILED + "-newer"]


def test_running_run_only_in_the_running_list_is_found_even_when_it_started_earlier() -> None:
    running = execution(FAILED + "-running", status="RUNNING", start=T0 - timedelta(hours=1))
    sfn = PagedSFN({None: [[]], "RUNNING": [[running]]}, described_for(running))
    blockers, partial = sfr.newer_or_running_same_run(sfn, SM_ARN, FAILED, T0, "2026-12-23")
    assert partial is None
    assert [b["execution_arn"] for b in blockers] == [FAILED + "-running"]


def test_failed_run_itself_in_a_list_does_not_block() -> None:
    failed = execution(FAILED)
    failed_running = execution(FAILED, status="RUNNING")
    sfn = PagedSFN(
        {None: [[failed]], "RUNNING": [[failed_running]]},
        described_for(failed_running),
    )
    blockers, partial = sfr.newer_or_running_same_run(sfn, SM_ARN, FAILED, T0, "2026-12-23")
    assert partial is None
    assert blockers == []


def test_reading_stops_at_the_first_run_that_started_before_the_failed_one() -> None:
    older = execution(FAILED + "-older", start=T0 - timedelta(hours=1))
    later_page = execution(FAILED + "-newer", start=T0 + timedelta(hours=1))
    sfn = PagedSFN({None: [[older], [later_page]]}, described_for(older, later_page))
    blockers, partial = sfr.newer_or_running_same_run(sfn, SM_ARN, FAILED, T0, "2026-12-23")
    assert partial is None
    assert blockers == []
    assert len([c for c in sfn.calls if c.get("statusFilter") is None]) == 1


@pytest.mark.parametrize("count", [sfr.MAX_LISTED, sfr.MAX_LISTED + 1])
def test_at_or_past_max_listed_with_another_page_refuses_a_partial_view(count: int) -> None:
    newer = [
        execution(f"{FAILED}-newer-{i}", start=T0 + timedelta(minutes=i + 1), run_date="2026-12-24")
        for i in range(count)
    ]
    older = execution(FAILED + "-older", start=T0 - timedelta(hours=1))
    sfn = PagedSFN({None: [newer, [older]]}, described_for(*newer, older))
    blockers, partial = sfr.newer_or_running_same_run(sfn, SM_ARN, FAILED, T0, "2026-12-23")
    assert blockers == []
    assert partial == f"more than {sfr.MAX_LISTED} executions to compare; refusing on a partial view."


def test_more_than_max_described_candidates_refuses() -> None:
    candidates = [
        execution(f"{FAILED}-candidate-{i}", start=T0 + timedelta(minutes=i + 1), run_date="2026-12-24")
        for i in range(sfr.MAX_DESCRIBED + 1)
    ]
    sfn = PagedSFN({None: [candidates]}, described_for(*candidates))
    blockers, partial = sfr.newer_or_running_same_run(sfn, SM_ARN, FAILED, T0, "2026-12-23")
    assert blockers == []
    assert partial == f"more than {sfr.MAX_DESCRIBED} newer or running executions to describe; refusing."


def test_exactly_max_described_candidates_do_not_refuse() -> None:
    candidates = [
        execution(f"{FAILED}-candidate-{i}", start=T0 + timedelta(minutes=i + 1), run_date="2026-12-24")
        for i in range(sfr.MAX_DESCRIBED)
    ]
    sfn = PagedSFN({None: [candidates]}, described_for(*candidates))
    blockers, partial = sfr.newer_or_running_same_run(sfn, SM_ARN, FAILED, T0, "2026-12-23")
    assert partial is None
    assert blockers == []


def test_newer_run_with_another_run_date_does_not_block() -> None:
    newer = execution(FAILED + "-newer", start=T0 + timedelta(hours=1), run_date="2026-12-24")
    sfn = PagedSFN({None: [[newer]]}, described_for(newer))
    blockers, partial = sfr.newer_or_running_same_run(sfn, SM_ARN, FAILED, T0, "2026-12-23")
    assert partial is None
    assert blockers == []


def test_run_without_input_run_date_is_compared_by_utc_day_of_its_start() -> None:
    # Local date is the 24th, but in UTC it is still the 23rd and so matches the failed run.
    same_utc_day = execution(
        FAILED + "-same-day",
        start=datetime(2026, 12, 24, 0, 30, tzinfo=timezone(timedelta(hours=2))),
    )
    same_utc_day["input"] = json.dumps({})
    next_utc_day = execution(FAILED + "-next-day", start=datetime(2026, 12, 24, 0, 30, tzinfo=timezone.utc))
    next_utc_day["input"] = json.dumps({})
    sfn = PagedSFN({None: [[same_utc_day, next_utc_day]]}, described_for(same_utc_day, next_utc_day))
    blockers, partial = sfr.newer_or_running_same_run(sfn, SM_ARN, FAILED, T0, "2026-12-23")
    assert partial is None
    assert [b["execution_arn"] for b in blockers] == [FAILED + "-same-day"]


@pytest.mark.parametrize(
    "gate",
    [
        None,
        {"is_market_hours": False, "reason": "after-close"},
        {"verdict": "proceed", "reason": "after-close"},
    ],
    ids=["no-answer", "no-verdict", "no-is-market-hours"],
)
def test_market_refusal_refuses_an_unverifiable_answer(gate: dict[str, object] | None) -> None:
    refusal = sfr.market_refusal(gate)
    assert refusal is not None
    assert "unverifiable" in refusal


class FunctionErrorFake(Fake):
    def invoke(self, *, FunctionName: str, Payload: bytes) -> dict[str, object]:
        return {"FunctionError": "Unhandled", "Payload": io.BytesIO(json.dumps(CLOSED).encode())}


def test_market_gate_function_error_refuses_even_when_its_payload_reads_closed() -> None:
    fake = FunctionErrorFake()
    out = go(fake, request())
    refused_with(fake, out, "market-hours gate unverifiable")


@pytest.mark.parametrize(
    "event_field",
    [
        {"source": "aws.states"},
        {"detail-type": "Step Functions Execution Status Change"},
    ],
    ids=["source-only", "detail-type-only"],
)
def test_eventbridge_event_with_either_field_alone_is_refused(event_field: dict[str, object]) -> None:
    fake = Fake()
    out = go(fake, request(**event_field))
    refused_with(fake, out, "EventBridge")


def test_marker_written_by_another_execution_is_not_degraded() -> None:
    marker = {"status": "DEGRADED", "execution_arn": FAILED + "-other"}
    assert sfr.marker_says_degraded(marker, FAILED) is False
    assert sfr.marker_says_degraded({"status": "DEGRADED", "execution_arn": FAILED}, FAILED) is True
