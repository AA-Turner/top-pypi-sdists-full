"""Rules that stop a scheduled check's result, a health stamp or a unit's blame going wrong."""

import io
import json
from datetime import datetime, timezone
from types import SimpleNamespace

import boto3
import pytest

from nousergon_lib import fleet_check_result, health, retired_uses, workflow_dispatch


def test_emit_dry_run_writes_nothing_to_fake_s3_even_when_test_writes_allowed(monkeypatch):
    """A trial run must not overwrite the real result when test writes are allowed."""
    writes = []

    class FakeS3:
        def put_object(self, **kwargs):
            writes.append(kwargs)

    monkeypatch.setattr(boto3, "client", lambda *args, **kwargs: FakeS3())
    monkeypatch.setenv(fleet_check_result.ALLOW_TEST_WRITES_ENV, "1")
    envelope = fleet_check_result.build(
        check_id="demo", label="Demo", status="ok", summary="fine", cadence_minutes=60
    )

    result = fleet_check_result.emit(envelope, dry_run=True, bucket="throwaway-bucket")

    assert result is None
    assert writes == []


def test_emit_writes_to_fake_s3_when_not_dry_run_and_test_writes_allowed(monkeypatch):
    """Allowing test writes must let a real run publish, so the dry-run test proves more than the guard."""
    writes = []

    class FakeS3:
        def put_object(self, **kwargs):
            writes.append(kwargs)

    monkeypatch.setattr(boto3, "client", lambda *args, **kwargs: FakeS3())
    monkeypatch.setenv(fleet_check_result.ALLOW_TEST_WRITES_ENV, "1")
    envelope = fleet_check_result.build(
        check_id="demo", label="Demo", status="ok", summary="fine", cadence_minutes=60
    )

    uri = fleet_check_result.emit(envelope, bucket="throwaway-bucket")

    assert uri is not None
    assert len(writes) == 1
    assert writes[0]["Bucket"] == "throwaway-bucket"


def test_read_health_treats_a_json_list_stamp_as_no_stamp():
    """A stamp that is valid JSON but not an object must read as unknown, not as a health record."""

    class FakeClient:
        def get_object(self, **kwargs):
            return {"Body": io.BytesIO(json.dumps(["not", "a", "stamp"]).encode())}

    assert health.read_health("demo", s3_client=FakeClient()) is None


def test_verify_fresh_s3_keeps_the_claim_when_s3_gives_no_last_modified():
    """A head response without LastModified must leave produced=True and not raise."""

    class FakeClient:
        def head_object(self, **kwargs):
            return {}

    deliverable = health.Deliverable(
        name="artifact", required=True, produced=True, detail="built", artifact_key="some/key"
    )

    result = health.verify_fresh_s3(
        deliverable,
        bucket="throwaway-bucket",
        s3_client=FakeClient(),
        since=datetime.now(timezone.utc),
    )

    assert result.produced is True
    assert result.name == "artifact"


@pytest.mark.parametrize(
    "stamp",
    [
        {"status": "ok"},
        {"status": "ok", "last_success": ""},
        {"status": "ok", "last_success": 123},
        {"status": "ok", "last_success": "not-a-date"},
    ],
)
def test_check_upstream_health_treats_unusable_last_success_as_stale(stamp):
    """A missing, empty, numeric or undated last_success must be unknown/stale with age -1, never raise.

    Making the ``isinstance(last_success, str) and last_success`` guard always true cannot change
    this test's outcome: ``fromisoformat`` rejects each non-string with TypeError (or a bad string
    with ValueError), both caught below, so the age stays -1 either way.
    """

    class FakeClient:
        def get_object(self, **kwargs):
            return {"Body": io.BytesIO(json.dumps(stamp).encode())}

    result = health.check_upstream_health(["demo"], s3_client=FakeClient())

    assert result["demo"] == {"status": "ok", "age_hours": -1.0, "stale": True}


def test_command_lines_ignores_an_empty_group_even_when_other_groups_have_processes(tmp_path, monkeypatch):
    """An empty control group must blame no unit; walking the whole hierarchy would blame another group."""
    cgroups = tmp_path / "cgroups"
    processes = tmp_path / "proc"
    (cgroups / "other.slice").mkdir(parents=True)
    (cgroups / "other.slice" / "cgroup.procs").write_text("1234\n", encoding="ascii")
    (processes / "1234").mkdir(parents=True)
    (processes / "1234" / "cmdline").write_bytes(b"/usr/bin/python\x00script.py\x00")
    monkeypatch.setattr(retired_uses, "CGROUPS", cgroups)
    monkeypatch.setattr(retired_uses, "PROCESSES", processes)

    assert list(retired_uses._command_lines("")) == []
    assert list(retired_uses._command_lines("other.slice")) == ["/usr/bin/python script.py "]


def test_main_returns_one_when_the_configuration_cannot_be_read(tmp_path):
    """An unreadable configuration must exit 1, not crash and not report a successful check."""
    missing = tmp_path / "does-not-exist.yaml"

    assert retired_uses.main(["--config", str(missing)]) == 1


def test_measure_logs_dispatch_step_for_a_real_run_and_dry_run_step_for_a_trial(monkeypatch, capsys):
    """A real dispatch and a trial run must name their step differently in the logged record."""
    monkeypatch.setattr(workflow_dispatch, "start", lambda target, dispatch: ("ok", "started", 204))
    target = SimpleNamespace(key="demo", repo="owner/repo", workflow="ci.yml", ref="main")
    config = SimpleNamespace(check_id="workflow-dispatch", cadence_minutes=60, targets=[target])
    now = datetime.now(timezone.utc)

    list(workflow_dispatch.measure(config, now, True))
    real_rows = [json.loads(line) for line in capsys.readouterr().out.splitlines() if line.strip()]
    list(workflow_dispatch.measure(config, now, False))
    trial_rows = [json.loads(line) for line in capsys.readouterr().out.splitlines() if line.strip()]

    assert [row["step"] for row in real_rows] == ["dispatch"]
    assert [row["step"] for row in trial_rows] == ["dry-run"]
