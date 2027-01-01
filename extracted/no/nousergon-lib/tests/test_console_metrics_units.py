"""Each test names the production failure it prevents. All names and figures are invented."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import boto3
import pytest
from moto import mock_aws

from nousergon_lib import component_registry, console_metrics
from nousergon_lib.component_registry import Metric

NOW = datetime(2026, 1, 10, 12, tzinfo=timezone.utc)
ENDED = NOW - timedelta(hours=6)


def component(**fields: object) -> dict[str, object]:
    """A registry row as its file gives it."""
    return {"owning_repo": "example", "lifecycle": "in-service", "substrate": "shared-box", "origin": "systemd:x",
            **fields}


def read(folder: Path, **found: dict[str, object]) -> list[console_metrics.Component]:
    """The components of registry files, read the way a run reads them. JSON is YAML."""
    for name, row in found.items():
        _ = (folder / f"{name}.yaml").write_text(json.dumps({"component_id": name, **row}), encoding="utf-8")
    return console_metrics.components(component_registry.load(folder), {}, {})


def test_a_crashed_service_reads_healthy_or_an_untold_one_gets_a_result() -> None:
    states: dict[str, tuple[str | None, str | None, datetime | None]] = {
        "crashed": ("failed", "success", ENDED),
        "bad-running": ("active", "exit-code", ENDED),
        "bad-ended": ("inactive", "exit-code", ENDED),
        "running": ("active", "success", ENDED),
        "ended": ("inactive", "success", ENDED),
        "no-state": (None, "success", ENDED),
        "no-result": ("active", None, ENDED),
        "no-time": ("inactive", "success", None),
    }
    document = console_metrics._UnitsDocument.model_validate({  # pyright: ignore[reportPrivateUsage]
        "generated_utc": NOW,
        "rows": [{"unit": f"{name}.service", "kind": "service", "active_state": active, "result": result,
                  "changed": changed} for name, (active, result, changed) in states.items()],
    })
    found = console_metrics.unit_results(document, "box", [f"box/{name}.service" for name in states])
    assert {key: (item.status, item.ran_at) for key, item in found.items()} == {
        "box/crashed.service": ("error", NOW),
        "box/bad-running.service": ("error", NOW),
        "box/bad-ended.service": ("error", NOW),
        "box/running.service": ("ok", NOW),
        "box/ended.service": ("ok", ENDED),
    }


def test_two_units_of_one_metric_overwrite_each_other_in_the_table(tmp_path: Path) -> None:
    def reports(unit: str) -> dict[str, object]:
        return component(state_from="health", cadence_minutes=60,
                         metrics=[{"name": "lines", "block": "did", "unit": unit}])

    with pytest.raises(component_registry.RegistryError) as refused:
        _ = read(tmp_path, a=reports("lines"), b=reports("items"), health=component(cadence_minutes=60))
    assert refused.value.problems == ["b: metric lines of health is declared two ways"]


def test_a_continuous_component_never_reads_stale_or_a_calendar_one_loses_its_cadence(tmp_path: Path) -> None:
    found = read(tmp_path, a=component(cadence="continuous", interval_minutes=10), b=component(cadence="weekday_sf"))
    assert [item.cadence_minutes for item in found] == [10, 3 * 1440]


def test_a_figure_that_is_no_number_or_a_day_in_another_form_reaches_the_table() -> None:
    lines = Metric(name="lines", block="did", unit="lines")
    found = console_metrics.day_rows("health", [
        {"day": "2026-01-07", "lines": float("nan")},
        {"day": "2026-01-08", "lines": float("inf")},
        {"day": "2026-01-09", "lines": float("-inf")},
        {"day": "20260110", "lines": 1},
        {"day": "2026-01-10", "lines": 2},
    ], [lines], None)
    assert [(item.day, item.value) for item in found] == [(date(2026, 1, 10), 2.0)]


@mock_aws
def test_a_missing_workflow_document_is_taken_for_an_empty_one() -> None:
    client = boto3.client("s3", region_name="us-east-1")
    client.create_bucket(Bucket="example-bucket")
    with pytest.raises(FileNotFoundError):
        _ = console_metrics.read_workflows(client, "example-bucket", "health", 60)
