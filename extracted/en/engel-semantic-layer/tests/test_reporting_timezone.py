from datetime import datetime
from pathlib import Path
import sys

import pytest
import yaml

from engel_semantic_layer import SemanticLayer, parse_query_request
from engel_semantic_layer import cli
from engel_semantic_layer.loader import SemanticConfigError


def write_model(tmp_path, timezone="Europe/Copenhagen", fixture="semantic_layer.yml"):
    source = Path(__file__).resolve().parents[1] / "examples" / fixture
    model = yaml.safe_load(source.read_text())
    if timezone is not None:
        model["semantic_layer"]["reporting_timezone"] = timezone
    path = tmp_path / "model.yml"
    path.write_text(yaml.safe_dump(model))
    return path


def test_reporting_date_is_shared_by_bucket_filters_and_rolling_lookback(tmp_path):
    layer = SemanticLayer.from_path(write_model(tmp_path))
    request = parse_query_request({
        "fromDate": "2026-04-01", "toDate": "2026-04-03", "timeGrain": "daily",
        "excludeToday": True, "rollingComparisons": [{"unit": "day", "periods": 7}],
    })
    sql = layer.compile_sql("metric_actual_primary", request)
    ref = "`demo-project-123456.analytics_wide.wide_metric_count_a`.`fulfilled_at`"
    assert (
        f"CASE TYPEOF({ref}) WHEN 'TIMESTAMP' THEN DATE(CAST({ref} AS TIMESTAMP), 'Europe/Copenhagen') "
        f"ELSE CAST({ref} AS DATE) END"
    ) in sql
    assert "DATE_TRUNC(CASE TYPEOF(" in sql
    assert "END >= DATE('2026-03-25')" in sql
    assert "END <= DATE('2026-04-02')" in sql
    assert "rolling_7_day" in sql


@pytest.mark.parametrize("time_calculation", ["calendar", "rolling"])
def test_cohort_dates_share_reporting_calendar(tmp_path, time_calculation):
    layer = SemanticLayer.from_path(write_model(tmp_path, fixture="cohorts.yml"))
    request = parse_query_request({"cohort": {
        "startDate": "2026-04-01", "timeGrain": "monthly", "deltaGrain": "daily",
        "timeCalculation": time_calculation,
    }})
    sql = layer.compile_sql("future_gbv", request)
    assert "DATE_TRUNC(CASE TYPEOF(" in sql
    activity = "CASE TYPEOF(`wide_bookings`.`created_at`)"
    cohort = "CASE TYPEOF(`wide_listings`.`first_successful_booking_at`)"
    delta_sql = sql.partition("DATE_DIFF(")[2].partition(" AS INT64)")[0]
    assert delta_sql.index(activity) < delta_sql.index(cohort)
    assert f"DATE_TRUNC({cohort}" in sql
    assert f"  {cohort}" in sql.partition("WHERE\n")[2]
    assert "END >= '2026-04-01'" in sql


def test_targets_use_model_calendar(tmp_path):
    layer = SemanticLayer.from_path(write_model(tmp_path))
    request = parse_query_request({
        "fromDate": "2026-04-01", "toDate": "2026-04-30", "timeGrain": "monthly",
        "targetSeries": "budget",
    })
    sql = layer.compile_sql("metric_actual_primary", request)
    target_sql = sql.partition("targets AS (")[2]
    target_day = "CASE TYPEOF(`demo-project-123456.analytics_prod.fct_targets_monthly`.`time`)"
    assert f"DATE_TRUNC({target_day}" in target_sql
    assert f"  AND {target_day}" in target_sql
    assert "END >= DATE('2026-04-01')" in target_sql


def test_unconfigured_model_keeps_legacy_sql(tmp_path):
    layer = SemanticLayer.from_path(write_model(tmp_path, None))
    sql = layer.compile_sql("metric_actual_primary", parse_query_request({
        "fromDate": "2026-04-01", "toDate": "2026-04-02", "timeGrain": "daily",
    }))
    assert "DATE_TRUNC(DATE(" in sql
    assert "TYPEOF(" not in sql


def test_conflicting_model_timezones_fail(tmp_path):
    write_model(tmp_path)
    (tmp_path / "other.yml").write_text("semantic_layer:\n  reporting_timezone: UTC\n")
    with pytest.raises(SemanticConfigError, match="conflicting reporting_timezone"):
        SemanticLayer.from_path(tmp_path)


@pytest.mark.parametrize("timezone", [False, "Europe/Copenhagen'", ""])
def test_malformed_model_timezones_fail(tmp_path, timezone):
    with pytest.raises(SemanticConfigError, match="reporting_timezone must be an IANA timezone name"):
        SemanticLayer.from_path(write_model(tmp_path, timezone))


@pytest.mark.parametrize("instant, local_day, completed_day", [
    ("2026-01-31T23:30:00+00:00", "2026-02-01", "2026-01-31"),
    ("2026-03-31T22:30:00+00:00", "2026-04-01", "2026-03-31"),
    ("2026-10-25T22:30:00+00:00", "2026-10-25", "2026-10-24"),
])
def test_cli_period_uses_model_today_and_excludes_it_once(
    tmp_path, monkeypatch, capsys, instant, local_day, completed_day
):
    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime.fromisoformat(instant).astimezone(tz)

    monkeypatch.setattr(cli, "datetime", FrozenDateTime)
    path = write_model(tmp_path)
    request = tmp_path / "request.json"
    monkeypatch.setattr(sys, "argv", [
        "engel", "compile", "--model-path", str(path), "--metric-id", "metric_actual_primary",
        "--period", "last 1 days", "--request", str(request),
    ])
    request.write_text('{"timeGrain":"daily"}')
    assert cli.main() == 0
    assert f"END <= DATE('{local_day}')" in capsys.readouterr().out
    request.write_text('{"timeGrain":"daily","excludeToday":true}')
    assert cli.main() == 0
    assert f"END <= DATE('{completed_day}')" in capsys.readouterr().out


def test_fixed_cli_period_does_not_consult_timezone_data(monkeypatch):
    def unexpected_clock(*_):
        pytest.fail("Fixed periods do not need a local clock")

    monkeypatch.setattr(cli, "_period_today", unexpected_clock)
    assert cli._apply_period({}, "2026", "Europe/Copenhagen") == {
        "fromDate": "2026-01-01T00:00:00Z", "toDate": "2026-12-31T23:59:59Z"
    }
