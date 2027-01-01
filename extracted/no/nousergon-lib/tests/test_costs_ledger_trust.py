"""The cost ledger's trust rules: graded cutoffs, the reference's tolerances, provider reconciliation,
the graded-figure history and the health line.

Every figure here is invented. None is any account's spend or budget.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from nousergon_lib.costs.ledger.trust import (
    MATCH_WITHIN,
    OUTBOX_ATTENTION_AFTER,
    UNGRADED_AFTER,
    Check,
    Reference,
    Track,
    compare,
    grade_aws,
    health,
    read_aws_reference,
    reconcile,
    track,
)

UTC = timezone.utc


# ----------------------------------------------------------------------------- compare


def test_compare_passes_a_gap_of_exactly_the_tolerance_and_fails_one_cent_more() -> None:
    """A wrong total one cent past max($1, 2%) would have gone unreported."""
    # Reference 100.00: the tolerance is max($1, 2%) = $2.00.
    assert compare("x", "X", 102.0, 100.0, "the reference").result == "pass"
    assert compare("x", "X", 98.0, 100.0, "the reference").result == "pass"
    assert compare("x", "X", 102.01, 100.0, "the reference").result == "fail"
    assert compare("x", "X", 97.99, 100.0, "the reference").result == "fail"


def test_compare_says_gap_when_failing_and_within_when_passing() -> None:
    """The health text saying 'gap' for a pass (or 'within' for a fail) would hide a wrong total."""
    failing = compare("x", "X", 200.0, 100.0, "the reference")
    assert failing.result == "fail"
    assert "gap $100" in failing.why and "within" not in failing.why
    passing = compare("x", "X", 101.0, 100.0, "the reference")
    assert passing.result == "pass"
    assert "within $1" in passing.why and "gap" not in passing.why


def test_compare_without_both_figures_is_unavailable() -> None:
    """A missing figure is never a pass, and the text names the missing side."""
    no_ledger = compare("x", "X", None, 100.0, "the reference", "the ledger did not read")
    assert no_ledger.result == "unavailable" and no_ledger.why == "the ledger did not read"
    no_reference = compare("x", "X", 1.0, None, "the reference")
    assert no_reference.result == "unavailable" and "reference" in no_reference.why


# ----------------------------------------------------------------------------- grade_aws


def aws_check(
    result: str = "pass",
    *,
    ledger: float = 100.0,
    reference_usd: float = 100.0,
    reference: str = "AWS EstimatedCharges",
    why: str = "agree",
) -> Check:
    return Check("aws", "AWS billing export", ledger, reference_usd, reference, result, why)


T0 = datetime(2026, 3, 1, 0, 0, tzinfo=UTC)


def test_grade_aws_is_not_comparable_on_day_two_and_graded_on_day_three() -> None:
    """Grading on a stand-down day compares two part-written figures."""
    check = aws_check()
    day_two = datetime(2026, 3, 2, 12, 0, tzinfo=UTC)
    day_three = datetime(2026, 3, 3, 12, 0, tzinfo=UTC)
    assert grade_aws(check, T0, T0, day_two).result == "not comparable"
    assert grade_aws(check, T0, T0, day_three).result == "pass"


def test_grade_aws_needs_a_time_on_both_sides_and_names_the_missing_side() -> None:
    """Without both cutoffs the two figures are of different moments and must not be graded."""
    check = aws_check()
    now = datetime(2026, 3, 10, 12, 0, tzinfo=UTC)
    no_summary = grade_aws(check, None, T0, now)
    assert no_summary.result == "not comparable" and "the billing reading" in no_summary.why
    no_ref = grade_aws(check, T0, None, now)
    assert no_ref.result == "not comparable" and "AWS EstimatedCharges" in no_ref.why


def test_grade_aws_grades_at_exactly_match_within_and_not_one_second_more() -> None:
    """Figures more than MATCH_WITHIN apart would be compared as if they were taken together."""
    check = aws_check()
    now = datetime(2026, 3, 10, 12, 0, tzinfo=UTC)
    at_limit = grade_aws(check, T0, T0 - MATCH_WITHIN, now)
    assert at_limit.result == "pass"
    past = grade_aws(check, T0, T0 - MATCH_WITHIN - timedelta(seconds=1), now)
    assert past.result == "not comparable"


def test_grade_aws_keeps_an_unavailable_check_unavailable() -> None:
    """An unavailable result must stay unavailable, never turn into a graded or not-comparable pass."""
    check = Check("aws", "AWS billing export", None, None, "AWS's own figure", "unavailable", "no source")
    day_two = datetime(2026, 3, 2, 12, 0, tzinfo=UTC)
    out = grade_aws(check, T0, T0, day_two)
    assert out.result == "unavailable" and out is check


# ----------------------------------------------------------------------------- read_aws_reference


class FakeMetrics:
    def __init__(self, points: list[dict[str, object]] | None = None, error: Exception | None = None) -> None:
        self.points = points or []
        self.error = error
        self.calls: list[dict[str, object]] = []

    def get_metric_statistics(self, **kwargs: object) -> dict[str, object]:
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return {"Datapoints": self.points}


class FakeBudgetsClient:
    def __init__(self, budgets: list[dict[str, object]] | None = None, error: Exception | None = None) -> None:
        self.budgets = budgets or []
        self.error = error
        self.calls: list[dict[str, object]] = []

    def describe_budgets(self, **kwargs: object) -> dict[str, object]:
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return {"Budgets": self.budgets}


class Denied(Exception):
    """The real Budgets failure: an AccessDenied error code on ``response``."""

    response: dict[str, dict[str, str]] = {"Error": {"Code": "AccessDenied"}}


AT = datetime(2026, 3, 20, 0, 0, tzinfo=UTC)
POINT_AT = datetime(2026, 3, 19, 23, 0, tzinfo=UTC)
BUDGET_UPDATED = datetime(2026, 3, 19, 23, 0, tzinfo=UTC)
PERIOD = "2026-03"
NOW = datetime(2026, 3, 20, 1, 0, tzinfo=UTC)
ACCOUNT_ID = "example-account"


def cw_point(usd: float = 42.5, at: datetime = POINT_AT) -> dict[str, object]:
    return {"Timestamp": at, "Maximum": usd}


def account_budget(amount: str = "12.34") -> dict[str, object]:
    return {
        "BudgetName": "example-budget",
        "TimeUnit": "MONTHLY",
        "BudgetType": "COST",
        "CalculatedSpend": {
            "ActualSpend": {"Amount": amount, "Unit": "USD"},
            "LastUpdatedTime": BUDGET_UPDATED,
        },
    }


def test_read_aws_reference_takes_the_cloudwatch_figure_when_there_is_one() -> None:
    """Skipping CloudWatch would fall to a budget figure that may not cover the same moment."""
    ref = read_aws_reference(
        FakeMetrics([cw_point()]), FakeBudgetsClient([account_budget()]), ACCOUNT_ID, None, AT, PERIOD, NOW
    )
    assert ref.usd == 42.5
    assert ref.at == POINT_AT
    assert "EstimatedCharges" in ref.name


def test_read_aws_reference_takes_the_budget_without_a_cloudwatch_figure() -> None:
    """No CloudWatch datapoint in the window leaves the account budget as the only reference."""
    ref = read_aws_reference(
        FakeMetrics([]), FakeBudgetsClient([account_budget()]), ACCOUNT_ID, None, AT, PERIOD, NOW
    )
    assert ref.usd == 12.34 and "Budgets" in ref.name and ref.at == BUDGET_UPDATED


def test_read_aws_reference_takes_the_budget_when_cloudwatch_raises() -> None:
    """A throttled CloudWatch call must not leave the AWS check with no reference at all."""
    ref = read_aws_reference(
        FakeMetrics(error=RuntimeError("throttled")),
        FakeBudgetsClient([account_budget()]),
        ACCOUNT_ID,
        None,
        AT,
        PERIOD,
        NOW,
    )
    assert ref.usd == 12.34 and "Budgets" in ref.name


def test_read_aws_reference_without_clients_names_no_reference_source() -> None:
    """With no client configured the text says so rather than reading None as a client."""
    ref = read_aws_reference(None, None, ACCOUNT_ID, None, AT, PERIOD, NOW)
    assert ref.usd is None and ref.why == "no reference source configured"


def test_read_aws_reference_needs_an_account_id_for_the_budget() -> None:
    """DescribeBudgets without an account id would be a call the ledger may not make."""
    budgets = FakeBudgetsClient([account_budget()])
    ref = read_aws_reference(None, budgets, None, None, AT, PERIOD, NOW)
    assert ref.usd is None and ref.why == "no reference source configured"
    assert budgets.calls == []


def test_read_aws_reference_takes_the_budget_only_in_the_current_month() -> None:
    """Last month's budget actual spend is not this month's reference."""
    april = datetime(2026, 4, 2, 0, 30, tzinfo=UTC)
    budgets = FakeBudgetsClient([account_budget()])
    ref = read_aws_reference(None, budgets, ACCOUNT_ID, None, AT, PERIOD, april)
    assert ref.usd is None and ref.why == "no reference source configured"
    assert budgets.calls == []


def test_read_aws_reference_names_each_gap_and_no_error_text() -> None:
    """A reference that cannot be read says why for each source, without the exception's own text."""
    cw = FakeMetrics(error=RuntimeError("secret-cloudwatch-token"))
    budgets = FakeBudgetsClient(error=Denied("secret-budget-token"))
    ref = read_aws_reference(cw, budgets, ACCOUNT_ID, None, AT, PERIOD, NOW)
    assert ref.usd is None
    assert "CloudWatch EstimatedCharges unreadable (RuntimeError)" in ref.why
    assert "AWS Budgets unreadable (AccessDenied)" in ref.why
    assert "secret-cloudwatch-token" not in ref.why and "secret-budget-token" not in ref.why


# ----------------------------------------------------------------------------- reconcile


RECON_NOW = datetime(2026, 3, 20, 1, 0, tzinfo=UTC)
REF = Reference(100.0, "AWS's own figure", "", datetime(2026, 3, 19, 23, 0, tzinfo=UTC))


def recon_doc(checked_at: str = "2026-03-20T00:00:00+00:00") -> dict[str, object]:
    return {
        "checked_at": checked_at,
        "totals": {"mtd_usd": 100.0},
        "providers": [
            {"key": "vendor_a", "label": "Vendor A", "mtd_usd": 19.0},
            {"key": "vendor_b", "label": "Vendor B", "mtd_usd": 4.0},
        ],
    }


def monitor(checked_at: object, providers: list[dict[str, object]] | None = None) -> dict[str, object]:
    doc: dict[str, object] = {
        "providers": providers
        if providers is not None
        else [
            {"key": "vendor_a", "mtd_usd": 19.0},
            {"key": "vendor_b", "mtd_usd": 4.0},
        ]
    }
    if checked_at is not None:
        doc["checked_at"] = checked_at
    return doc


def test_reconcile_compares_no_provider_when_the_snapshot_is_missing() -> None:
    """With no snapshot the provider lines cannot be compared, and the note says so."""
    checks, note = reconcile(recon_doc(), None, REF, RECON_NOW, {})
    assert [c.check_id for c in checks] == ["aws"]
    assert "snapshot is unreadable" in note


def test_reconcile_compares_no_provider_when_the_snapshot_has_no_time() -> None:
    """A snapshot with no checked_at cannot be placed against the reading."""
    checks, note = reconcile(recon_doc(), monitor(None), REF, RECON_NOW, {})
    assert [c.check_id for c in checks] == ["aws"]
    assert "snapshot is unreadable" in note


def test_reconcile_compares_at_exactly_five_minutes_and_not_one_minute_more() -> None:
    """A snapshot written after the reading copied it describes a different moment."""
    at_five, _ = reconcile(
        recon_doc(), monitor("2026-03-20T00:05:00+00:00"), REF, RECON_NOW, {}
    )
    by_id = {c.check_id: c for c in at_five}
    assert by_id["vendor_a"].result == "pass" and by_id["vendor_b"].result == "pass"
    past_five, note = reconcile(recon_doc(), monitor("2026-03-20T00:06:00+00:00"), REF, RECON_NOW, {})
    assert [c.check_id for c in past_five] == ["aws"]
    assert "ran after the reading" in note


def test_reconcile_fails_a_line_the_snapshot_does_not_have() -> None:
    """A provider line the snapshot dropped must be a failure, not silently skipped."""
    partial = monitor("2026-03-20T00:00:00+00:00", [{"key": "vendor_a", "mtd_usd": 19.0}])
    checks, _ = reconcile(recon_doc(), partial, REF, RECON_NOW, {})
    by_id = {c.check_id: c for c in checks}
    assert by_id["vendor_a"].result == "pass"
    assert by_id["vendor_b"].result == "fail" and "has no such provider" in by_id["vendor_b"].why


# ----------------------------------------------------------------------------- track


TRACK_NOW = datetime(2026, 3, 10, 6, 0, tzinfo=UTC)
FIG_A = datetime(2026, 3, 10, 0, 0, tzinfo=UTC)
FIG_B = datetime(2026, 3, 17, 0, 0, tzinfo=UTC)


def test_track_grading_the_same_aws_figure_twice_is_one_entry_and_a_new_one_appends() -> None:
    """Keying by the figure's moment must replace a repeat and keep a new figure separate."""
    first = track(None, aws_check("pass"), FIG_A, FIG_A, TRACK_NOW)
    assert len(first.graded) == 1 and first.graded[0]["graded_utc"] == TRACK_NOW.isoformat()
    prev = {"aws_graded": first.graded, "graded_clock_utc": first.clock_from.isoformat()}
    second = track(prev, aws_check("pass"), FIG_A, FIG_A, TRACK_NOW + timedelta(hours=1))
    assert len(second.graded) == 1
    assert second.graded[-1]["graded_utc"] == (TRACK_NOW + timedelta(hours=1)).isoformat()
    other = track(prev, aws_check("pass"), FIG_B, FIG_B, TRACK_NOW + timedelta(hours=1))
    assert len(other.graded) == 2


def test_track_an_ungraded_result_adds_no_entry() -> None:
    """A not-comparable or unavailable result must not enter the graded history."""
    first = track(None, aws_check("pass"), FIG_A, FIG_A, TRACK_NOW)
    prev = {"aws_graded": first.graded, "graded_clock_utc": first.clock_from.isoformat()}
    result = track(prev, aws_check("not comparable"), FIG_B, FIG_B, TRACK_NOW + timedelta(hours=1))
    assert result.graded == first.graded


def test_track_a_graded_result_without_a_reference_time_adds_no_entry() -> None:
    """Without the AWS figure's moment the entry cannot be keyed, so none is recorded."""
    first = track(None, aws_check("pass"), FIG_A, FIG_A, TRACK_NOW)
    prev = {"aws_graded": first.graded, "graded_clock_utc": first.clock_from.isoformat()}
    result = track(prev, aws_check("pass"), None, FIG_B, TRACK_NOW + timedelta(hours=1))
    assert result.graded == first.graded


def test_track_sets_the_clock_on_a_graded_result() -> None:
    """A graded check restarts the ungraded timer."""
    old = datetime(2026, 3, 1, 0, 0, tzinfo=UTC)
    prev = {"aws_graded": [], "graded_clock_utc": old.isoformat()}
    result = track(prev, aws_check("pass"), FIG_A, FIG_A, TRACK_NOW)
    assert result.clock_from == TRACK_NOW


def test_track_sets_the_clock_on_the_first_two_days_of_the_month() -> None:
    """On a stand-down day the clock restarts even without a graded check."""
    old = datetime(2026, 2, 27, 0, 0, tzinfo=UTC)
    prev = {"aws_graded": [], "graded_clock_utc": old.isoformat()}
    for day in (1, 2):
        now = datetime(2026, 3, day, 6, 0, tzinfo=UTC)
        assert track(prev, None, None, None, now).clock_from == now


def test_track_keeps_the_clock_when_nothing_is_graded_after_the_stand_down() -> None:
    """From the third day on, an ungraded run leaves the clock where it was, so the page eventually fires."""
    old = datetime(2026, 3, 1, 0, 0, tzinfo=UTC)
    prev = {"aws_graded": [], "graded_clock_utc": old.isoformat()}
    now = datetime(2026, 3, 3, 6, 0, tzinfo=UTC)
    assert track(prev, None, None, None, now).clock_from == old


def test_track_keeps_at_most_five_entries() -> None:
    """The history rides in the health line, so it must stay bounded."""
    result = track(None, None, None, None, TRACK_NOW)
    for n in range(6):
        ref_at = FIG_A + timedelta(days=n)
        prev = {"aws_graded": result.graded, "graded_clock_utc": result.clock_from.isoformat()}
        result = track(prev, aws_check("pass"), ref_at, ref_at, TRACK_NOW + timedelta(days=n))
    assert len(result.graded) == 5
    assert result.graded[0]["ref_at"] == (FIG_A + timedelta(days=1)).isoformat()
    assert result.graded[-1]["ref_at"] == (FIG_A + timedelta(days=5)).isoformat()


# ----------------------------------------------------------------------------- health


HEALTH_NOW = datetime(2026, 3, 20, 12, 0, tzinfo=UTC)
HEALTH_DOC: dict[str, object] = {"checked_at": HEALTH_NOW.isoformat()}


def stale_rows(count: int) -> list[dict[str, object]]:
    return [
        {"line_id": f"s{i}", "service": f"line-{i}", "status": "stale", "data_through": "2026-03-01"}
        for i in range(count)
    ]


def test_health_without_an_aws_line_leaves_every_aws_field_empty() -> None:
    """A run with no AWS line must publish an empty AWS block and not raise."""
    h = health([], [], "2 of 2 provider lines match", HEALTH_DOC, HEALTH_NOW)
    for key in ("aws_result", "aws_ledger_usd", "aws_reference_usd", "aws_gap_usd", "aws_reference"):
        assert h[key] is None, key
    assert h["reconciliation_text"] == "no AWS lines"
    assert h["checks"] == []
    assert h["status"] == "ok"


def test_health_one_aws_failure_is_attention_and_two_in_a_row_give_a_condition() -> None:
    """One failure warns; only a second in a row raises reconciliation-failed and pages."""
    failing = aws_check("fail", ledger=200.0, why="the export disagrees")
    once = health([], [failing], "note", HEALTH_DOC, HEALTH_NOW, tracked=Track([], 1, HEALTH_NOW))
    assert once["status"] == "attention" and once["conditions"] == []
    assert once["reconciliation"] == "fail once"
    twice = health([], [failing], "note", HEALTH_DOC, HEALTH_NOW, tracked=Track([], 2, HEALTH_NOW))
    assert twice["status"] == "error" and twice["conditions"] == ["reconciliation-failed"]


def test_health_ungraded_after_the_window_gives_a_condition() -> None:
    """More than UNGRADED_AFTER without a graded check pages; exactly the window does not."""
    old = HEALTH_NOW - UNGRADED_AFTER - timedelta(seconds=1)
    late = health([], [], "note", HEALTH_DOC, HEALTH_NOW, tracked=Track([], 0, old))
    assert "reconciliation-ungraded" in late["conditions"] and late["status"] == "error"
    at_limit = HEALTH_NOW - UNGRADED_AFTER
    on_time = health([], [], "note", HEALTH_DOC, HEALTH_NOW, tracked=Track([], 0, at_limit))
    assert "reconciliation-ungraded" not in on_time["conditions"]


def test_health_rows_waiting_past_the_outbox_limit_give_attention() -> None:
    """Rows waiting for the database longer than OUTBOX_ATTENTION_AFTER turn the line amber."""
    waited = HEALTH_NOW - OUTBOX_ATTENTION_AFTER - timedelta(minutes=1)
    h = health([], [], "note", HEALTH_DOC, HEALTH_NOW, pending_since=waited)
    assert h["attention"] == ["outbox-unflushed"] and h["status"] == "attention"
    assert "Rows have waited" in h["headline"]
    at_limit = HEALTH_NOW - OUTBOX_ATTENTION_AFTER
    h_on_time = health([], [], "note", HEALTH_DOC, HEALTH_NOW, pending_since=at_limit)
    assert h_on_time["attention"] == [] and "Rows have waited" not in h_on_time["headline"]


def test_health_names_missing_sources_in_the_text() -> None:
    """A missing source must be named in the headline so the total is known to be unknown."""
    h = health([], [], "note", HEALTH_DOC, HEALTH_NOW, missing=[("aws", "the AWS CUR export")])
    assert h["missing_sources"] == ["the AWS CUR export"]
    assert "Total unknown: no figures from the AWS CUR export" in h["headline"]
    assert h["status"] == "attention"


def test_health_names_nine_stale_lines_as_eight_and_says_and_more_only_past_eight() -> None:
    """Nine stale lines must be cut at eight with 'and more'; eight must be listed in full."""
    nine = health(stale_rows(9), [], "note", HEALTH_DOC, HEALTH_NOW)
    assert nine["stale_sources"] == 9
    assert "line-7" in nine["stale_lines"] and "line-8" not in nine["stale_lines"]
    assert "and more" in nine["headline"]
    eight = health(stale_rows(8), [], "note", HEALTH_DOC, HEALTH_NOW)
    assert eight["stale_sources"] == 8
    assert "line-7" in eight["stale_lines"] and "and more" not in eight["headline"]


def test_health_says_cannot_check_only_when_the_aws_reference_is_unavailable() -> None:
    """An unavailable reference says why it could not be checked; a pass must not claim that."""
    unavailable = Check("aws", "AWS billing export", None, None, "AWS's own figure", "unavailable", "no source")
    h = health([], [unavailable], "note", HEALTH_DOC, HEALTH_NOW)
    assert h["reconciliation"] == "cannot check" and h["aws_result"] == "unavailable"
    assert "Cannot check AWS billing export against AWS's own figure: no source" in h["headline"]
    assert h["status"] == "attention"
    passing = aws_check("pass")
    h_pass = health([], [passing], "note", HEALTH_DOC, HEALTH_NOW)
    assert h_pass["reconciliation"] == "pass" and "Cannot check" not in h_pass["headline"]
    assert h_pass["status"] == "ok"
