"""`lazaret approve`, `reject` and `checks`."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from lazaret_ml.cli import app
from lazaret_ml.config import SECRET_NAMES
from lazaret_ml.runs import Check, Mode, RunState, RunStore, Status
from test_promote import passed_run

KEY = "k" * 40
CONFIG = """
storage:
  trusted_bucket: s3://bucket/models/
  quarantine_bucket: s3://bucket/quarantine/
  region: us-west-2
policy:
  allowed_formats: [safetensors]
  allowed_licenses: [mit]
approvals:
  required: 1
  approvers: [ana@example.com, ben@example.com]
"""


@pytest.fixture
def config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for name in [*SECRET_NAMES, "LAZARET_APPROVER"]:
        monkeypatch.delenv(name, raising=False)
    path = tmp_path / "lazaret.yaml"
    path.write_text(CONFIG, encoding="utf-8")
    return path


def store(config: Path) -> RunStore:
    return RunStore(config.parent / "runs", KEY)


def saved(config: Path, warn: bool = True, mode: Mode = Mode.NORMAL) -> RunState:
    run = passed_run(config.parent / "work", mode)
    if warn:
        scan = run.step("scan")
        scan.checks.append(Check(name="modelaudit", status=Status.WARNING, detail="odd global"))
        scan.status = Status.WARNING
    store(config).save(run)
    return run


def cli(config: Path, *args: str, env: dict[str, str] | None = None):  # type: ignore[no-untyped-def]
    base = ["--config", str(config), "--env-file", str(config.parent / ".env")]
    return CliRunner().invoke(app, [*base, *args], env={"LAZARET_STATE_KEY": KEY, **(env or {})})


def test_approve_signs_off_the_warnings(config: Path) -> None:
    run = saved(config)
    result = cli(
        config,
        "approve",
        run.run_id,
        "--check",
        "scan/modelaudit",
        "--reason",
        "known lab",
        "--by",
        "ana@example.com",
        "--json",
    )
    assert result.exit_code == 0, result.output
    data = json.loads(result.stdout)
    assert data["approvals"][0]["by"] == "ana@example.com"
    assert data["promotable"] is True
    again = store(config).load(run.run_id, require_mac=True)
    assert again.approvals[0].reason == "known lab"
    assert again.approvals[0].warnings_digest == again.warnings_digest()
    assert again.approvals[0].checks == ["scan/modelaudit"]


def routine_run(config: Path) -> RunState:
    run = passed_run(config.parent / "work")
    scan = run.step("scan")
    scan.checks.append(Check(name="modelaudit", status=Status.WARNING, detail="odd global"))
    scan.status = Status.WARNING
    diff = run.step("weight-diff")
    diff.checks.append(
        Check(name="base", status=Status.WARNING, detail="not applicable: x", routine=True)
    )
    diff.status = Status.WARNING
    store(config).save(run)
    return run


def test_routine_sign_off_leaves_findings_open(config: Path) -> None:
    run = routine_run(config)
    by = ["--by", "ana@example.com", "--json"]
    result = cli(config, "approve", run.run_id, "--routine", "--reason", "no base", *by)
    assert result.exit_code == 0, result.output
    data = json.loads(result.stdout)
    assert data["approvals"][0]["checks"] == ["weight-diff/base"]
    assert data["blockers"] == ["1 warning(s) need sign-off: scan/modelaudit (0/1)"]
    again = cli(config, "approve", run.run_id, "--routine", "--reason", "again", *by)
    assert "already signed off" in json.loads(again.stdout)["error"]
    done = cli(config, "approve", run.run_id, "--check", "scan/modelaudit", "--reason", "lab", *by)
    assert json.loads(done.stdout)["promotable"] is True


@pytest.mark.parametrize(
    ("args", "error"),
    [
        ([], "name the warnings"),
        (["--check", "scan/nope"], "not a current warning: scan/nope"),
    ],
)
def test_approve_needs_named_current_warnings(config: Path, args: list[str], error: str) -> None:
    run = saved(config)
    result = cli(
        config, "approve", run.run_id, *args, "--reason", "ok", "--by", "ana@example.com", "--json"
    )
    assert result.exit_code == 2
    assert error in json.loads(result.stdout)["error"]


def test_routine_only_with_no_routine_warnings(config: Path) -> None:
    run = saved(config)
    result = cli(
        config,
        "approve",
        run.run_id,
        "--routine",
        "--reason",
        "ok",
        "--by",
        "ana@example.com",
        "--json",
    )
    assert "no routine warnings" in json.loads(result.stdout)["error"]


def test_approve_takes_the_approver_from_the_environment(config: Path) -> None:
    run = saved(config)
    result = cli(
        config,
        "approve",
        run.run_id,
        "--check",
        "scan/modelaudit",
        "--reason",
        "ok",
        env={"LAZARET_APPROVER": "Ben@Example.com"},
    )
    assert result.exit_code == 0, result.output
    assert "Signed off by Ben@Example.com" in result.stdout
    assert "scan/modelaudit: odd global" in result.stdout
    assert "Approved by Ben@Example.com" in result.stdout


def test_approve_needs_a_listed_approver(config: Path) -> None:
    run = saved(config)
    result = cli(
        config,
        "approve",
        run.run_id,
        "--check",
        "scan/modelaudit",
        "--reason",
        "ok",
        "--by",
        "eve@example.com",
        "--json",
    )
    assert result.exit_code == 2
    assert "not listed in approvals.approvers" in json.loads(result.stdout)["error"]
    result = cli(
        config, "approve", run.run_id, "--check", "scan/modelaudit", "--reason", "ok", "--json"
    )
    assert "--by or LAZARET_APPROVER" in json.loads(result.stdout)["error"]
    assert store(config).load(run.run_id).approvals == []


def test_approve_needs_a_reason(config: Path) -> None:
    run = saved(config)
    result = cli(
        config,
        "approve",
        run.run_id,
        "--check",
        "scan/modelaudit",
        "--reason",
        "  ",
        "--by",
        "ana@example.com",
        "--json",
    )
    assert result.exit_code == 2 and "give a reason" in json.loads(result.stdout)["error"]


def test_approve_refuses_a_run_with_nothing_to_sign_off(config: Path) -> None:
    run = saved(config, warn=False)
    result = cli(
        config,
        "approve",
        run.run_id,
        "--check",
        "scan/modelaudit",
        "--reason",
        "ok",
        "--by",
        "ana@example.com",
        "--json",
    )
    assert result.exit_code == 2
    assert "no warnings" in json.loads(result.stdout)["error"]


def test_approve_once_per_person(config: Path) -> None:
    run = saved(config)
    args = [
        "approve",
        run.run_id,
        "--check",
        "scan/modelaudit",
        "--reason",
        "ok",
        "--by",
        "ana@example.com",
        "--json",
    ]
    assert cli(config, *args).exit_code == 0
    result = cli(config, *args)
    assert result.exit_code == 2 and "already signed off" in json.loads(result.stdout)["error"]


def test_an_approval_never_clears_testing_mode(config: Path) -> None:
    run = saved(config, mode=Mode.TESTING)
    result = cli(
        config,
        "approve",
        run.run_id,
        "--check",
        "scan/modelaudit",
        "--reason",
        "ok",
        "--by",
        "ana@example.com",
        "--json",
    )
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["promotable"] is False
    assert "run is in testing mode" in data["blockers"]


def test_decisions_need_authentic_run_state(config: Path) -> None:
    run = saved(config)
    path = store(config).path(run.run_id)
    path.write_text(path.read_text().replace("odd global", "nothing"), encoding="utf-8")
    result = cli(
        config,
        "approve",
        run.run_id,
        "--check",
        "scan/modelaudit",
        "--reason",
        "ok",
        "--by",
        "ana@example.com",
        "--json",
    )
    assert result.exit_code == 2
    base = ["--config", str(config), "--env-file", str(config.parent / ".env")]
    no_key = CliRunner().invoke(
        app, [*base, "reject", run.run_id, "--reason", "no", "--by", "ana@example.com"]
    )
    assert no_key.exit_code == 2 and "LAZARET_STATE_KEY" in no_key.output


def test_reject_is_final(config: Path) -> None:
    run = saved(config)
    result = cli(
        config,
        "reject",
        run.run_id,
        "--reason",
        "looks like typosquat",
        "--by",
        "ben@example.com",
        "--json",
    )
    assert result.exit_code == 0, result.output
    data = json.loads(result.stdout)
    assert data["promotable"] is False
    assert "rejected by ben@example.com: looks like typosquat" in data["blockers"]
    for args in (
        [
            "approve",
            run.run_id,
            "--check",
            "scan/modelaudit",
            "--reason",
            "fine",
            "--by",
            "ana@example.com",
            "--json",
        ],
        ["reject", run.run_id, "--reason", "again", "--by", "ana@example.com", "--json"],
    ):
        again = cli(config, *args)
        assert (
            again.exit_code == 2
            and "was rejected by ben@example.com" in json.loads(again.stdout)["error"]
        )
    status = cli(config, "status", run.run_id)
    assert "Rejected by ben@example.com" in status.stdout


def test_a_rejected_run_is_never_promoted(config: Path) -> None:
    run = saved(config)
    run.sign_off("ana@example.com", "fine")
    store(config).save(run)
    cli(config, "reject", run.run_id, "--reason", "no", "--by", "ben@example.com")
    result = cli(config, "promote", run.run_id, "--json")
    assert result.exit_code == 1
    assert json.loads(result.stdout)["promoted"] is None


def test_checks_lists_every_check(config: Path) -> None:
    run = saved(config)
    result = cli(config, "checks", run.run_id, "--json")
    assert result.exit_code == 0
    rows = json.loads(result.stdout)["checks"]
    assert {
        "step": "scan",
        "name": "modelaudit",
        "status": "warning",
        "detail": "odd global",
        "items": [],
        "routine": False,
        "approvers": [],
    } in rows
    assert {row["step"] for row in rows} == {s.id for s in run.steps if s.checks}


def test_checks_for_one_step(config: Path) -> None:
    run = saved(config)
    result = cli(config, "checks", run.run_id, "--step", "scan")
    assert result.exit_code == 0
    lines = result.stdout.strip().splitlines()
    assert len(lines) == 3 and all(line.startswith("scan") for line in lines[:2])
    assert "odd global" in lines[1]
    assert lines[2].strip() == "finding; signed off by nobody yet"


def test_checks_shows_every_line_of_a_shortened_detail(config: Path) -> None:
    run = passed_run(config.parent / "work")
    scan = run.step("scan")
    lines = [f"f{n}.pkl: odd" for n in range(8)]
    scan.checks.append(
        Check(name="fickling", status=Status.WARNING, detail="5 shown (+3 more)", items=lines)
    )
    store(config).save(run)
    result = cli(config, "checks", run.run_id, "--step", "scan")
    assert all(f"- {line}" in result.stdout for line in lines)


def test_checks_refuses_an_unknown_step(config: Path) -> None:
    run = saved(config)
    result = cli(config, "checks", run.run_id, "--step", "nope", "--json")
    assert result.exit_code == 2 and "unknown step" in json.loads(result.stdout)["error"]


def test_decision_says_where_the_run_stands(config: Path) -> None:
    from lazaret_ml.config import load_config
    from lazaret_ml.decisions import decision

    approvals = load_config(config).approvals
    run = saved(config)
    assert decision(run, approvals) == "needs-review"
    run.sign_off("ana@example.com", "checked")
    assert decision(run, approvals) == "promotable"
    gpu = run.step("gpu-test")
    gpu.status, saved_checks = Status.PENDING, gpu.checks
    gpu.checks = []
    assert decision(run, approvals) == "waiting"
    gpu.status, gpu.checks = Status.PASSED, saved_checks
    run.step("scan").checks.append(Check(name="x", status=Status.FAILED, detail="bad"))
    assert decision(run, approvals) == "failed"
    run.stopped = "the Hub could not be read"
    assert decision(run, approvals) == "stopped"
    assert decision(saved(config, mode=Mode.TESTING), approvals) == "failed"
