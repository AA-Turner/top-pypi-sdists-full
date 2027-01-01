import json
from contextlib import contextmanager
from time import time

import httpx
import pytest
from typer.testing import CliRunner

from cosmosforge.client import cli
from cosmosforge.client.ladder import _load_ladder


@pytest.mark.parametrize(("failures", "passed"), [
    (["test_instruction_alignment", "task_toml_schema", "task_readme"], True),
    (["well_specified"], False),
    (["test_instruction_alignment", "task_toml_schema", "task_name"], False),
])
def test_results_ladder_keeps_original_review_status(monkeypatch, failures, passed):
    criteria = [
        {"name": name, "outcome": ("fail" if name in failures else
                                    "not_applicable" if name == "do_not_modify_enforced" else "pass"),
         "explanation": "example"}
        for name in _load_ladder()
    ]
    task = {"task_id": "science/task", "passed": False, "checks": [
        {"name": "rubrics", "status": "failed", "criteria": criteria},
    ]}
    _serve_results(monkeypatch, {"tasks": [task]})
    runner = CliRunner()
    result = runner.invoke(cli.app, ["results", "run-old", "--output", "json"])
    assert result.exit_code == 0, result.output
    rendered = json.loads(result.output)["report"]["tasks"][0]
    assert rendered["passed"] is False
    check = rendered["checks"][0]
    assert check["status"] == "failed" and check["criteria"] == criteria
    assert check["ladder_check"]["passed"] is passed
    if passed:
        assert check["ladder_check"]["failures"] == {"P0": 0, "P1": 2, "P2": 1}
        table = runner.invoke(cli.app, ["results", "run-old"])
        assert table.exit_code == 0, table.output
        assert any("ladder_check" in line and "PASS" in line for line in table.output.splitlines())
        assert "task_readme" in table.output


def test_results_error_is_short_in_table_and_complete_in_json(monkeypatch):
    error = "Check trial failed with NonZeroAgentExitCodeError: " + "x" * 300 + "\nprompt body"
    _serve_results(monkeypatch, {"task_id": "science/task", "checks": [
        {"name": "rubrics", "status": "error", "details": [error]},
    ]})
    runner = CliRunner()
    table = runner.invoke(cli.app, ["results", "run-old"])
    assert table.exit_code == 0, table.output
    assert "NonZeroAgentExitCodeError" in table.output
    assert "prompt body" not in table.output and "x" * 110 not in table.output
    assert any("ladder_check" in line and "N/A" in line for line in table.output.splitlines())
    details = runner.invoke(cli.app, ["results", "run-old", "--details"])
    assert "prompt body" in details.output
    result = runner.invoke(cli.app, ["results", "run-old", "--output", "json"])
    check = json.loads(result.output)["report"]["checks"][0]
    assert check["details"] == [error]
    assert check["ladder_check"]["passed"] is None


def _serve_results(monkeypatch, report):
    class Client:
        def get(self, path, *, params):
            assert path == "/runs/run-old"
            assert params == {"include_progress": "true"}
            return httpx.Response(200, json={"state": "done", "report": report})

    @contextmanager
    def fake_client(_config):
        yield Client()

    monkeypatch.setattr(cli, "load_config", lambda: object())
    monkeypatch.setattr(cli, "_client", fake_client)


def test_results_keeps_latest_action_without_raw_log_noise(monkeypatch):
    class Client:
        def get(self, path, *, params):
            assert params == {"include_progress": "true"}
            tasks = [
                {"task_id": "science/koopman", "trial_index": 1, "state": "running",
                 "backend": "k8s", "progress": {
                     "stage": "Agent", "updated_at": time(),
                     "step": "/logs/agent/claude-code.txt",
                     "log_source": "/logs/agent/claude-code.txt",
                     "log_lines": ['clipped","description":"Test Newton HJB","session_id":"abc"}',
                                   '{"type":"heartbeat"}'],
                 }},
                {"task_id": "science/koopman", "trial_index": 2, "state": "running",
                 "backend": "docker", "progress": {
                     "stage": "Verifier", "updated_at": time(),
                     "log_lines": ["test_solution PASSED [ 50%]"],
                 }},
            ]
            return httpx.Response(200, json={"state": "running", "tasks": tasks})

    @contextmanager
    def fake_client(_config):
        yield Client()

    monkeypatch.setattr(cli, "load_config", lambda: object())
    monkeypatch.setattr(cli, "_client", fake_client)
    runner = CliRunner()
    command = ["results", "run-live"]
    compact = runner.invoke(cli.app, command, terminal_width=80)
    assert compact.exit_code == 0, compact.output
    assert all(word in compact.output for word in ("Trial", "Backend", "running"))
    assert "Folder: science" in compact.output
    rows = [line for line in compact.output.splitlines() if "koopman" in line]
    assert len(rows) == 2
    assert "Task ID" in compact.output and all("#1" in row for row in rows)
    assert "ACK" in rows[0] and "Test Newton HJB" in rows[0]
    assert "Docker" in rows[1] and "test_solution PASSED" in rows[1]
    assert not any(noise in compact.output for noise in ("heartbeat", "session_id", "claude-code.txt"))
    for flags in (["--details"], ["--output", "json"]):
        result = runner.invoke(cli.app, command + flags, terminal_width=100)
        assert result.exit_code == 0, result.output
        assert "heartbeat" in result.output


def test_folder_results_summary_failures_usage_and_separators(monkeypatch):
    def task(name, failures):
        return {"task_id": name, "backend": "docker", "passed": False, "checks": [
            {"name": "rubrics", "status": "failed", "criteria": [
                {"name": name, "outcome": "fail" if name in failures else "pass",
                 "explanation": "Needs clearer units" if name in failures else "Hidden passing explanation"}
                for name in _load_ladder()],
             "trials": [{"index": 1, "agent_usage": {"steps": 83}}]},
            {"name": "oracle-nop", "status": "passed"}],
            "runs": [{"agent": "oracle", "reward": 1, "passed": True}]}
    _serve_results(monkeypatch, {"tasks": [
        task("folder/one", {"task_readme"}), task("folder/two", {"well_specified"}),
        {"task_id": "folder/error", "checks": [{"name": "rubrics", "status": "error",
                                               "details": ["Agent timed out"]}]},
    ]})
    runner = CliRunner()
    result = runner.invoke(cli.app, ["results", "run-old"], terminal_width=140)
    assert result.exit_code == 0, result.output
    assert "Ladder: 1 PASS | 1 FAIL | 1 unavailable / pending | 3 tasks" in result.output
    assert result.output.splitlines().count("---") == 2
    assert "#1 folder/one" in result.output and "#3 folder/error" in result.output
    assert "task_readme" in result.output and "well_specified" in result.output
    assert "Needs clearer units" in result.output and "Agent timed out" in result.output
    assert "Hidden passing explanation" not in result.output
    assert "oracle: reward=" not in result.output
    assert "rubrics attempt #1 trial #1" in result.output and "steps=83" in result.output
    assert "Backend: docker" in result.output and "oracle-nop" in result.output
    full = runner.invoke(cli.app, ["results", "run-old", "--details"], terminal_width=140)
    assert full.exit_code == 0, full.output
    assert "Hidden passing explanation" in full.output and "oracle: reward=" in full.output
