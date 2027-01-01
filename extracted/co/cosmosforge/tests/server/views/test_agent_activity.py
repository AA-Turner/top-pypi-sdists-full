from datetime import datetime, timezone
from types import SimpleNamespace

from cosmosforge import config
from cosmosforge.server.views import agent_activity


def test_no_agent_log_means_no_activity(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path)
    root = tmp_path / "run-1/harbor/default__task/attempt"
    root.mkdir(parents=True)
    monkeypatch.setattr(agent_activity.subprocess, "run", lambda *args, **kwargs:
                        SimpleNamespace(returncode=0, stdout=""))
    assert agent_activity.last_active_at("run-1", [
        {"task_id": "default/task", "attempt_id": "attempt"}]) is None


def test_activity_uses_matching_container_agent_log(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path)
    root = tmp_path / "run-1/harbor/default__task/attempt"
    root.mkdir(parents=True)
    calls = []

    def fake_run(command, **kwargs):
        calls.append(command)
        if command[:2] == ["docker", "ps"]:
            return SimpleNamespace(returncode=0, stdout=(
                f"matching\t{root}/codex-binary-compose.yaml\n"
                f"unrelated\t{tmp_path}/run-2/harbor/default__task/other.yaml\n"))
        return SimpleNamespace(returncode=0, stdout="1794647000\n")

    monkeypatch.setattr(agent_activity.subprocess, "run", fake_run)
    assert agent_activity.last_active_at("run-1", [
        {"task_id": "default/task", "attempt_id": "attempt"}]) == (
        datetime.fromtimestamp(1794647000, timezone.utc).isoformat())
    assert [command[2] for command in calls if command[:2] == ["docker", "exec"]] == [
        "matching"]


def test_claude_log_is_activity_even_when_codex_log_is_absent(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path)
    root = tmp_path / "run-1/harbor/default__task/attempt"
    root.mkdir(parents=True)
    def fake_run(command, **kwargs):
        if command[:2] == ["docker", "ps"]:
            return SimpleNamespace(returncode=0, stdout=f"matching\t{root}/claude-binary-compose.yaml\n")
        assert "/logs/agent/claude-code.txt" in command
        return SimpleNamespace(returncode=1, stdout="1794647000\n")
    monkeypatch.setattr(agent_activity.subprocess, "run", fake_run)
    assert agent_activity.last_active_at("run-1", [
        {"task_id": "default/task", "attempt_id": "attempt"}]) == (
        datetime.fromtimestamp(1794647000, timezone.utc).isoformat())
