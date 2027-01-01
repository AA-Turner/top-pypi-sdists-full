"""The rules of :mod:`nousergon_lib.run_check` that other tests do not pin."""

from __future__ import annotations

import argparse
import json
import math
import threading
import warnings
from datetime import datetime, timedelta, timezone

import pytest

from nousergon_lib import run_check

NOW = datetime(2026, 7, 29, 20, 0, tzinfo=timezone.utc)


def _m(key="a", state="ok", detail="d", value=None, condition=None):
    return run_check.Measurement(
        key=key,
        state=state,
        detail=detail,
        observed_at=NOW,
        max_age=timedelta(hours=1),
        final_at=NOW,
        value=value,
        condition=condition,
    )


def test_store_rows_without_publish_prints_the_document_and_makes_no_client(monkeypatch, capsys):
    def no_client(*_args, **_kwargs):
        pytest.fail("store_rows made an S3 client without publish")

    monkeypatch.setattr(run_check.importlib, "import_module", no_client)
    rows = [{"repo": "example", "lines": 3}]
    run_check.store_rows("c", rows, bucket="example-bucket", now=NOW, publish=False)
    assert json.loads(capsys.readouterr().out) == {"generated_utc": NOW.isoformat(), "rows": rows}


def test_store_rows_with_publish_writes_the_document_under_the_given_name(monkeypatch):
    puts = []

    class FakeS3:
        def put_object(self, **kwargs):
            puts.append(kwargs)

    fake_boto3 = type("FakeBoto3", (), {"client": staticmethod(lambda name: FakeS3())})
    monkeypatch.setattr(run_check.importlib, "import_module", lambda name: fake_boto3)
    monkeypatch.setattr(run_check.rehearsal, "rehearsal_token", lambda: None)
    rows = [{"repo": "example", "lines": 3}]
    run_check.store_rows("c", rows, bucket="example-bucket", now=NOW, publish=True, name="table")

    assert len(puts) == 1
    put = puts[0]
    assert put["Bucket"] == "example-bucket"
    assert put["Key"] == "ops/checks/c/table.json"
    assert put["ContentType"] == "application/json"
    assert json.loads(put["Body"]) == {"generated_utc": NOW.isoformat(), "rows": rows}


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
def test_measurement_refuses_non_finite_values(value):
    with pytest.raises(ValueError, match="finite"):
        _m(value=value)


@pytest.mark.parametrize("value", [0, -3, None])
def test_measurement_accepts_zero_a_negative_number_and_no_value(value):
    assert _m(value=value).value == value


def test_derive_names_a_missing_and_a_repeated_measurement():
    status, _summary, findings = run_check.derive([], ["a"], NOW, NOW)
    assert status == "error"
    assert findings == [{"key": "a", "detail": "expected but not measured"}]

    status, _summary, findings = run_check.derive([_m("a"), _m("a")], ["a"], NOW, NOW)
    assert status == "error"
    assert findings == [{"key": "a", "detail": "measured 2 times"}]


def test_summary_limit_keeps_an_exact_summary_whole_and_cuts_one_more_without_cutting_findings():
    prefix = "0 of 1 ok. a: "
    detail = "x" * (run_check.SUMMARY_LIMIT - len(prefix))

    status, summary, findings = run_check.derive([_m("a", state="attention", detail=detail)], ["a"], NOW, NOW)
    assert status == "attention"
    assert summary == prefix + detail
    assert len(summary) == run_check.SUMMARY_LIMIT
    assert findings == [{"key": "a", "detail": detail}]

    longer = detail + "y"
    status, summary, findings = run_check.derive([_m("a", state="attention", detail=longer)], ["a"], NOW, NOW)
    assert status == "attention"
    assert summary == (prefix + longer)[: run_check.SUMMARY_LIMIT - 1] + "\u2026"
    assert len(summary) == run_check.SUMMARY_LIMIT
    assert findings == [{"key": "a", "detail": longer}]


def test_a_finding_has_a_condition_only_from_an_attention_measurement():
    status, _summary, findings = run_check.derive(
        [_m("a", state="attention", condition="found")], ["a"], NOW, NOW
    )
    assert status == "attention"
    assert findings == [{"key": "a", "detail": "d", "condition": "found"}]

    _status, _summary, findings = run_check.derive([_m("b", state="attention")], ["b"], NOW, NOW)
    assert findings == [{"key": "b", "detail": "d"}]

    status, _summary, findings = run_check.derive(
        [_m("c", state="unknown", condition="ignored")], ["c"], NOW, NOW
    )
    assert status == "error"
    assert findings == [{"key": "c", "detail": "d"}]

    status, _summary, findings = run_check.derive([_m("d", state="ok", condition="ignored")], ["d"], NOW, NOW)
    assert status == "ok"
    assert findings == []


def test_day_row_leaves_out_missing_and_unknown_values_and_is_none_when_none_are_left():
    measured = [
        _m("with", value=3.5),
        _m("without"),
        _m("unknown", state="unknown", value=9.0),
    ]
    assert run_check.day_row(measured, ["with", "without", "unknown"], NOW, NOW) == {
        "day": "2026-07-29",
        "with": 3.5,
    }
    assert run_check.day_row([_m("without")], ["without"], NOW, NOW) is None
    assert run_check.day_row([_m("unknown", state="unknown", value=1.0)], ["unknown"], NOW, NOW) is None


def test_a_warning_during_a_check_prints_its_type_and_not_its_text(capsys):
    def measure():
        warnings.warn("invented-secret warning", UserWarning, stacklevel=2)
        return [_m("a")]

    run_check.run_check("c", measure, label="C", expected=("a",), bucket="example-bucket",
                        cadence_minutes=1, grace_minutes=1)
    captured = capsys.readouterr()
    assert "warning UserWarning; its text is withheld" in captured.err
    assert "invented-secret" not in captured.out + captured.err


def test_an_uncaught_error_during_a_check_prints_its_type_and_place_without_its_text(capsys):
    def fail():
        raise ValueError("invented-secret error")

    def measure():
        thread = threading.Thread(target=fail)
        thread.start()
        thread.join()
        return [_m("a")]

    run_check.run_check("c", measure, label="C", expected=("a",), bucket="example-bucket",
                        cadence_minutes=1, grace_minutes=1)
    captured = capsys.readouterr()
    assert "uncaught ValueError at test_run_check_rules.py:" in captured.err
    assert "invented-secret" not in captured.out + captured.err


def test_print_location_without_an_exception_names_its_type(capsys):
    run_check._print_location(ValueError, None)
    assert capsys.readouterr().err == "uncaught ValueError; its text is withheld\n"


@pytest.mark.parametrize("flag", ["--cadence-minutes", "--grace-minutes"])
def test_minutes_options_refuse_non_positive_or_text_and_accept_one(flag):
    parser = argparse.ArgumentParser()
    run_check.add_arguments(parser, check_id="c")
    valid = ["--bucket", "b", "--cadence-minutes", "1", "--grace-minutes", "1"]
    args = parser.parse_args(valid)
    assert (args.cadence_minutes, args.grace_minutes) == (1, 1)

    index = valid.index(flag) + 1
    for bad in ("0", "-1", "text"):
        argv = list(valid)
        argv[index] = bad
        with pytest.raises(SystemExit) as refused:
            parser.parse_args(argv)
        assert refused.value.code == 2
