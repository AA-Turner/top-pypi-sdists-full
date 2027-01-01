from contextlib import contextmanager
from datetime import datetime, timezone

import httpx
from rich.console import Console
from typer.testing import CliRunner

from cosmosforge.client import cli
from cosmosforge.client.commands import runs as run_commands


RUNS = {
    "run-old": {
        "state": "done", "passed": True,
        "meta": {"task_id": "legacy-task", "started_at": "2026-11-13T18:04:43"},
    },
    "run-new": {
        "state": "done", "passed": False,
        "total": 1, "completed": 1, "error": 0, "running": 0, "queued": 0,
        "meta": {"kind": "eval", "task_id": "default/sum-task",
                 "task_ids": ["default/sum-task"], "checks": ["format", "ngrams"],
                 "started_at": "2026-11-13T22:53:27"},
    },
    "run-rollout": {
        "state": "done", "passed": True,
        "total": 1, "completed": 1, "error": 0, "running": 0, "queued": 0,
        "meta": {"kind": "rollout",
                 "task_id": "sm-nd-chronology-exp/sm-nd-chronology-v01",
                 "harness": "codex", "model": "deepseek-flash", "n": 2,
                 "started_at": "2026-11-13T23:05:00"},
    },
}


def _mock_client(monkeypatch, expected_params=None):
    class Client:
        def get(self, path, *, params):
            assert path == "/runs"
            if expected_params is not None:
                assert params == expected_params
            return httpx.Response(200, json=RUNS)

    @contextmanager
    def client(_config):
        yield Client()

    monkeypatch.setattr(run_commands, "load_config", lambda: object())
    monkeypatch.setattr(cli, "_client", client)


def test_runs_table_is_newest_first(monkeypatch):
    _mock_client(monkeypatch)
    result = CliRunner().invoke(cli.app, ["runs"])
    assert result.exit_code == 0, result.output
    assert result.output.index("run-rollout") < result.output.index("run-new")
    assert result.output.index("run-new") < result.output.index("run-old")
    assert "default/sum-task" in result.output
    assert "format, ngrams" in result.output
    assert "FAIL" in result.output
    assert "Review" in result.output and "Rollout" in result.output
    assert "Done / Error / Running / Downloading / Pending" in result.output


def test_runs_limit_and_json(monkeypatch):
    _mock_client(monkeypatch)
    limited = CliRunner().invoke(cli.app, ["runs", "--limit", "1"])
    assert limited.exit_code == 0, limited.output
    assert "run-rollout" in limited.output
    assert "run-new" not in limited.output
    assert "run-old" not in limited.output
    assert "Showing 1 of 3 runs" in limited.output
    raw = CliRunner().invoke(cli.app, ["runs", "--output", "json"])
    assert raw.exit_code == 0, raw.output
    assert "run-old" in raw.output and "run-new" in raw.output


def test_runs_sends_filter_and_limit_and_bounds_json(monkeypatch):
    _mock_client(monkeypatch, {"kind": "review", "limit": 1})
    result = CliRunner().invoke(cli.app, ["runs", "--type", "review", "--limit", "1",
                                          "--output", "json"])
    assert result.exit_code == 0, result.output
    assert "run-new" in result.output
    assert "run-old" not in result.output and "run-rollout" not in result.output


def test_runs_rejects_unknown_output(monkeypatch):
    _mock_client(monkeypatch)
    result = CliRunner().invoke(cli.app, ["runs", "--output", "csv"])
    assert result.exit_code != 0


def test_rollout_row_shows_harness_model_and_progress():
    row = run_commands._row("run-rollout", {
        "state": "running", "total": 5, "completed": 2,
        "meta": {"kind": "rollout", "task_id": "batch", "harness": "codex",
                 "model": "deepseek-flash", "n": 3, "backend": "k8s"}})
    assert row[2] == "Rollout"
    assert row[3] == "codex / deepseek-flash N=3"
    assert row[4] == "2 / 0 / 0 / 0 / 3"
    assert row[6] == "View details"
    assert row[-1] == "k8s"


def test_last_active_uses_agent_timestamp_only():
    now = datetime(2026, 11, 14, 9, 0, tzinfo=timezone.utc)
    active = {"state": "running", "last_agent_active_at": "2026-11-14T08:58:30Z"}
    assert run_commands._last_active(active, now) == "1min ago"
    assert run_commands._last_active({"state": "running"}, now) == "-"
    assert run_commands._last_active({**active, "state": "done"}, now) == "-"


def test_downloading_is_split_from_running_without_changing_pending():
    row = run_commands._row('run', {'state': 'running', 'total': 10,
                                   'completed': 2, 'error': 1, 'running': 4,
                                   'downloading': 3, 'meta': {'kind': 'rollout'}})
    assert row[4] == '2 / 1 / 1 / 3 / 3'
    assert row[5] == 'running'
    assert row[-1] == "docker"


def test_review_result_links_to_details_for_rubrics_or_folder():
    rubric = run_commands._row("run-rubric", {"state": "done", "passed": False,
        "meta": {"kind": "eval", "task_id": "default/task",
                 "task_ids": ["default/task"], "checks": ["rubrics"]}})
    folder = run_commands._row("run-folder", {"state": "running", "total": 100,
        "completed": 3, "error": 1, "running": 2, "queued": 94,
        "meta": {"kind": "eval", "task_id": "batch",
                 "task_ids": ["batch/task"]}})
    assert rubric[6] == folder[6] == "View details"
    assert folder[4] == "3 / 1 / 2 / - / 94"
    assert folder[2] == "Review"


def test_runs_type_filter_applies_to_table_and_json(monkeypatch):
    _mock_client(monkeypatch)
    reviews = CliRunner().invoke(cli.app, ["runs", "--type", "review"])
    assert reviews.exit_code == 0, reviews.output
    assert "run-new" in reviews.output and "run-rollout" not in reviews.output
    rollouts = CliRunner().invoke(cli.app, ["runs", "--type", "rollout",
                                             "--output", "json"])
    assert rollouts.exit_code == 0, rollouts.output
    assert "run-rollout" in rollouts.output and "run-new" not in rollouts.output
    invalid = CliRunner().invoke(cli.app, ["runs", "--type", "refine"])
    assert invalid.exit_code != 0


def test_wide_runs_table_keeps_full_target_and_type(monkeypatch):
    _mock_client(monkeypatch)
    monkeypatch.setattr(run_commands, "Console", lambda: Console(width=220, color_system=None))
    result = CliRunner().invoke(cli.app, ["runs", "--limit", "1"])
    assert result.exit_code == 0, result.output
    assert "sm-nd-chronology-exp/sm-nd-chronology-v01" in result.output
    assert "Type" in result.output and "Rollout" in result.output


def test_target_filters_search_before_limit_and_include_batch(monkeypatch):
    import json
    monkeypatch.setitem(RUNS, "run-batch", {
        "meta": {"task_id": "batch1", "task_ids": ["batch1/sum-task"],
                 "started_at": "2026-11-01T00:00:00"}, "state": "done"})
    _mock_client(monkeypatch, expected_params={})
    for args in (["--folder", "batch1"], ["--task", "batch1/sum-task"],
                 ["--folder", "batch1", "--task", "sum-task"]):
        result = CliRunner().invoke(cli.app, ["runs", *args, "--limit", "1", "--output", "json"])
        assert result.exit_code == 0, result.output
        assert list(json.loads(result.output)) == ["run-batch"]
    result = CliRunner().invoke(cli.app, ["runs", "--task", "sum-task", "--output", "json"])
    assert set(json.loads(result.output)) == {"run-new", "run-batch"}
    result = CliRunner().invoke(cli.app, ["runs", "--folder", "batch", "--output", "json"])
    assert json.loads(result.output) == {}
