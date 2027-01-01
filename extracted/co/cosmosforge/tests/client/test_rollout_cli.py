from contextlib import contextmanager

import httpx
import pytest
from typer.testing import CliRunner

from cosmosforge.client import cli


def test_rollout_cli_sends_trials_and_run_concurrency(monkeypatch):
    requests = []

    class Client:
        def post(self, path, data):
            requests.append((path, data))
            return httpx.Response(202, json={"run_id": "run-1",
                                             "backend": "k8s" if path.endswith("/k8s") else "docker"})

    @contextmanager
    def fake_client(_config):
        yield Client()

    monkeypatch.setattr(cli, "load_config", lambda: object())
    monkeypatch.setattr(cli, "_client", fake_client)
    result = CliRunner().invoke(cli.app, ["rollout", "batch", "-n", "3",
                                              "--concurrency", "2", "--detach"])
    assert result.exit_code == 0, result.output
    assert requests[0][0] == "/rollout"
    assert requests[0][1]["n"] == 3
    assert requests[0][1]["concurrency"] == 2
    assert requests[0][1]["harness"] == "claude-code"
    assert requests[0][1]["model"] == "DeepSeek-V4.1-Flash-1214-YC"
    assert "max_concurrency" not in requests[0][1]
    result = CliRunner().invoke(cli.app, ["rollout", "batch", "--k8s", "--detach",
                                          "--max-concurrency", "20"])
    assert result.exit_code == 0, result.output
    assert requests[-1][0] == "/rollout/k8s"
    assert requests[-1][1]["max_concurrency"] == 20
    result = CliRunner().invoke(cli.app, ["rollout", "batch", "--max-concurrency", "0"])
    assert result.exit_code == 2
    assert len(requests) == 2


@pytest.mark.parametrize("harness", ["codex", "pi"])
def test_rollout_cli_accepts_kimi_with_other_agents(monkeypatch, harness):
    requests = []

    class Client:
        def post(self, path, data):
            requests.append(data)
            return httpx.Response(202, json={"run_id": "run-kimi"})

    @contextmanager
    def fake_client(_config):
        yield Client()

    monkeypatch.setattr(cli, "load_config", lambda: object())
    monkeypatch.setattr(cli, "_client", fake_client)
    result = CliRunner().invoke(cli.app, ["rollout", "task", "--harness", harness, "--model",
                                           "kimi-k3.1-pro", "--detach"])
    assert result.exit_code == 0, result.output
    assert requests[0]["harness"] == harness
    assert requests[0]["model"] == "kimi-k3.1-pro"
