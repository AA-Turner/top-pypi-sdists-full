"""What a whole run of ``console_metrics.measure`` says it read, wrote, and could not read."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import boto3
import pytest
from moto import mock_aws

from nousergon_lib import component_registry, console_metrics

BUCKET = "example-bucket"
NOW = datetime(2026, 1, 10, 12, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    monkeypatch.setenv("DATABASE_URL", "postgresql://unused")


@pytest.fixture
def s3(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("AWS_REGION", "us-east-1")
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-1")
        client.create_bucket(Bucket=BUCKET)
        yield client


def _components(tmp_path: Path, files: dict[str, str]) -> list[console_metrics.Component]:
    folder = tmp_path / "0"
    folder.mkdir()
    for name, text in files.items():
        _ = (folder / name).write_text(text, encoding="utf-8")
    return console_metrics.components(component_registry.load(folder), {folder: "gen"}, {"gen": "Gen"})


def _put(s3, key: str, body: object) -> None:
    data = body if isinstance(body, bytes) else json.dumps(body).encode()
    _ = s3.put_object(Bucket=BUCKET, Key=f"ops/checks/{key}", Body=data)


def _measure(
    monkeypatch: pytest.MonkeyPatch,
    found: list[console_metrics.Component],
    options: console_metrics.Options,
    *,
    runs: bool = True,
) -> tuple[dict[str, object], list[tuple[str, str, console_metrics.Tables]]]:
    calls: list[tuple[str, str, console_metrics.Tables]] = []

    def fake_store(database_url: str, schema: str, rows: console_metrics.Tables) -> bool:
        calls.append((database_url, schema, rows))
        return runs

    monkeypatch.setattr(console_metrics, "read_registry", lambda *_args: (found, "c" * 40))
    monkeypatch.setattr(console_metrics, "store", fake_store)
    verdict = {item.key: item for item in console_metrics.measure(options, NOW)}
    return verdict, calls


def test_a_dry_run_does_not_store_or_write_and_says_so(
    s3, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    found = _components(tmp_path, {
        "a.yaml": "component_id: a\nowning_repo: example\nlifecycle: in-service\nsubstrate: shared-box\n"
                  "origin: systemd:a.timer\ncadence_minutes: 60\n",
    })
    calls: list[object] = []

    def fake_store(*args: object) -> bool:
        calls.append(args)
        return True

    monkeypatch.setattr(console_metrics, "read_registry", lambda *_args: (found, "c" * 40))
    monkeypatch.setattr(console_metrics, "store", fake_store)
    options = console_metrics.Options(BUCKET, "example/registry", None, "console", "console-metrics", None, False)
    verdict = {item.key: item for item in console_metrics.measure(options, NOW)}
    assert calls == []
    assert s3.list_objects_v2(Bucket=BUCKET).get("Contents", []) == []
    assert verdict["store"].state == "ok"
    assert "a dry run" in verdict["store"].detail


@pytest.mark.parametrize("runs", [True, False])
def test_the_store_verdict_says_when_component_run_day_is_missing(
    s3, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, runs: bool
) -> None:
    found = _components(tmp_path, {
        "a.yaml": "component_id: a\nowning_repo: example\nlifecycle: in-service\nsubstrate: shared-box\n"
                  "origin: systemd:a.timer\ncadence_minutes: 60\n",
    })
    options = console_metrics.Options(BUCKET, "example/registry", None, "console", "console-metrics", None, True)
    verdict, calls = _measure(monkeypatch, found, options, runs=runs)
    assert len(calls) == 1
    if runs:
        assert verdict["store"].state == "ok"
        assert "component_run_day" not in verdict["store"].detail
    else:
        assert verdict["store"].state == "unknown"
        assert "component_run_day is missing" in verdict["store"].detail


def test_an_unreadable_check_is_named_while_the_other_results_are_still_written(
    s3, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    found = _components(tmp_path, {
        "a.yaml": "component_id: a\nowning_repo: example\nlifecycle: in-service\nsubstrate: shared-box\n"
                  "origin: systemd:a.timer\ncadence_minutes: 60\n",
        "b.yaml": "component_id: b\nowning_repo: example\nlifecycle: in-service\nsubstrate: shared-box\n"
                  "origin: systemd:b.timer\ncadence_minutes: 60\n",
    })
    _put(s3, "a/latest.json", b"not JSON")
    _put(s3, "b/latest.json", {
        "check_id": "b", "status": "ok", "summary": "b fine", "ran_at": NOW.isoformat(), "cadence_minutes": 60,
    })
    _put(s3, "console-metrics/rows.json", {"rows": [{
        "check_id": "a", "status": "attention", "summary": "a last", "ran_at": NOW.isoformat(),
        "cadence_minutes": 60, "run_id": "old",
    }]})
    options = console_metrics.Options(BUCKET, "example/registry", None, "console", "console-metrics", None, True)
    verdict, calls = _measure(monkeypatch, found, options)
    assert verdict["results"].state == "unknown"
    assert "could not be read" in verdict["results"].detail
    assert "a (JSONDecodeError)" in verdict["results"].detail
    assert verdict["store"].state == "ok"
    assert "1 of them the last result of a check that could not be read" in verdict["store"].detail
    written = {row[0]: row[1] for row in calls[0][2].check_result}
    assert written == {"a": "attention", "b": "ok"}
    page = json.loads(s3.get_object(Bucket=BUCKET, Key="ops/checks/console-metrics/rows.json")["Body"].read())["rows"]
    by_id = {row["component_id"]: row for row in page}
    assert (by_id["a"]["state"], by_id["b"]["state"]) == ("attention", "ok")


def test_readable_checks_name_no_unreadable_or_kept_result(
    s3, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    found = _components(tmp_path, {
        "a.yaml": "component_id: a\nowning_repo: example\nlifecycle: in-service\nsubstrate: shared-box\n"
                  "origin: systemd:a.timer\ncadence_minutes: 60\n",
    })
    _put(s3, "a/latest.json", {
        "check_id": "a", "status": "ok", "summary": "a fine", "ran_at": NOW.isoformat(), "cadence_minutes": 60,
    })
    options = console_metrics.Options(BUCKET, "example/registry", None, "console", "console-metrics", None, True)
    verdict, _calls = _measure(monkeypatch, found, options)
    assert verdict["results"].state == "ok"
    assert "could not be read" not in verdict["results"].detail
    assert verdict["store"].state == "ok"
    assert "last result of a check that could not be read" not in verdict["store"].detail


def test_results_name_the_workflow_and_unit_counts_and_their_checks_when_given(
    s3, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    found = _components(tmp_path, {
        "wf.yaml": "component_id: wf\nowning_repo: example\nlifecycle: in-service\n"
                   "substrate: github-actions\norigin: example/.github/workflows/ci.yml\ncadence_minutes: 60\n",
        "box.yaml": "component_id: box\nowning_repo: example\nlifecycle: in-service\n"
                    "substrate: ec2-always-on\norigin: systemd:foo.service\ncadence_minutes: 1440\n",
    })
    _put(s3, "health/rows.json", {
        "generated_utc": NOW.isoformat(),
        "rows": [{"origin": "example/.github/workflows/ci.yml", "state": "ok", "detail": "green"}],
    })
    _put(s3, "trading-box-units/units.json", {
        "generated_utc": NOW.isoformat(),
        "rows": [{"unit": "foo.service", "kind": "service", "active_state": "active", "result": "success",
                  "changed": NOW.isoformat()}],
    })
    options = console_metrics.Options(
        BUCKET, "example/registry", None, "console", "console-metrics", "health", True,
        units_checks={"ec2-always-on": "trading-box-units"},
    )
    verdict, _calls = _measure(monkeypatch, found, options)
    assert verdict["results"].state == "ok"
    detail = verdict["results"].detail
    assert "1 workflows have theirs from health" in detail
    assert "1 units have theirs from trading-box-units" in detail


def test_results_name_no_workflow_or_unit_counts_when_not_given(
    s3, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    found = _components(tmp_path, {
        "a.yaml": "component_id: a\nowning_repo: example\nlifecycle: in-service\nsubstrate: shared-box\n"
                  "origin: systemd:a.timer\ncadence_minutes: 60\n",
    })
    _put(s3, "a/latest.json", {
        "check_id": "a", "status": "ok", "summary": "a fine", "ran_at": NOW.isoformat(), "cadence_minutes": 60,
    })
    options = console_metrics.Options(BUCKET, "example/registry", None, "console", "console-metrics", None, True)
    verdict, _calls = _measure(monkeypatch, found, options)
    assert verdict["results"].state == "ok"
    detail = verdict["results"].detail
    assert "workflows have theirs" not in detail
    assert "units have theirs" not in detail


def test_findings_that_are_not_mappings_undeclared_or_without_a_number_give_no_row(
    s3, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    found = _components(tmp_path, {
        "a.yaml": "component_id: a\nowning_repo: example\nlifecycle: in-service\nsubstrate: shared-box\n"
                  "origin: systemd:a.timer\ncadence_minutes: 60\nmetrics:\n"
                  "  - {name: lines, block: did, unit: lines}\n"
                  "  - {name: landed, block: did, unit: items}\n"
                  "  - {name: coverage, block: quality, unit: percent}\n"
                  "  - {name: bugs, block: quality, unit: bugs}\n",
    })
    _put(s3, "a/latest.json", {
        "check_id": "a", "status": "ok", "summary": "a fine", "ran_at": NOW.isoformat(), "cadence_minutes": 60,
        "findings": [
            "not a mapping",
            {"key": "lines", "value": 1},
            {"key": "undeclared", "value": 2},
            {"key": "landed", "value": 3},
            {"key": "coverage"},
            {"key": "bugs", "value": 4},
        ],
    })
    options = console_metrics.Options(BUCKET, "example/registry", None, "console", "console-metrics", None, True)
    verdict, calls = _measure(monkeypatch, found, options)
    assert verdict["results"].state == "ok"
    rows = calls[0][2].metric_day
    assert {(row[1], row[4]) for row in rows} == {("lines", 1.0), ("landed", 3.0), ("bugs", 4.0)}


def test_a_component_with_alarms_is_not_looked_for_among_check_results(s3, tmp_path: Path) -> None:
    found = _components(tmp_path, {
        "alarm.yaml": "component_id: alarm\nowning_repo: example\nlifecycle: in-service\nsubstrate: lambda\n"
                      "origin: lambda:x\ncadence: event_driven\nalarms: [loud]\n",
    })
    _put(s3, "alarm/latest.json", {
        "check_id": "alarm", "status": "ok", "summary": "would be a check", "ran_at": NOW.isoformat(),
    })
    assert console_metrics.read_results(s3, BUCKET, found) == ({}, [], {})


def test_read_registry_refuses_an_archive_that_holds_two_folders(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def fetch(_org: str, _repo: str, _commit: str, _token: str, folder: Path) -> None:
        for name, component_id in (("one", "one"), ("two", "two")):
            registry = folder / name / "gen" / "observability.d"
            registry.mkdir(parents=True)
            _ = (registry / f"{component_id}.yaml").write_text(
                f"component_id: {component_id}\nowning_repo: example\nlifecycle: in-service\n"
                "substrate: shared-box\norigin: systemd:x\ncadence_minutes: 60\n",
                encoding="utf-8",
            )

    monkeypatch.setattr(console_metrics, "newest", lambda *_args: SimpleNamespace(sha="0" * 40))
    monkeypatch.setattr(console_metrics, "fetch", fetch)
    with pytest.raises(console_metrics.Unreadable, match="one folder"):
        _ = console_metrics.read_registry("example/registry", "t", None)
