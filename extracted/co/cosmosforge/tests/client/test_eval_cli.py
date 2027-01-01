from contextlib import contextmanager

import httpx
import pytest
from typer.testing import CliRunner

from cosmosforge.client import cli


@pytest.mark.parametrize(("report_fields", "expected"), [
    ({"checks": [{"name": "format", "status": "passed"}]}, "format"),
    ({"kind": "rollout", "harness": "codex", "model": "test-model", "n": 1,
      "best_at_n": 1.0, "trials": [{"index": 1, "reward": 1.0}]}, "best@N"),
])
def test_results_shows_available_reports_and_outstanding_tasks(monkeypatch, report_fields, expected):
    report = {"task_id": "folder/finished", "passed": True, **report_fields}
    payload = {"state": "running", "total": 3, "completed": 1, "running": 1,
               "downloading": 1, "error": 1, "passed": None, "tasks": [
                   {"task_id": "folder/finished", "state": "done"},
                   {"task_id": "folder/waiting", "state": "running", "phase": "downloading"},
                   {"task_id": "folder/failed", "state": "error", "error": "worker failed"},
               ], "report": {"passed": None, "tasks": [report], "errors": [
                   {"task_id": "folder/failed", "error": "worker failed"}]}}

    @contextmanager
    def fake_client(_config):
        yield httpx.Client(transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json=payload)), base_url="http://test")

    monkeypatch.setattr(cli, "load_config", lambda: object())
    monkeypatch.setattr(cli, "_client", fake_client)
    runner = CliRunner()
    result = runner.invoke(cli.app, ["results", "run-test"], env={"COLUMNS": "120"})
    assert result.exit_code == 0, result.output
    for value in ("1/3 done", "1 downloading", expected, "folder/finished",
                  "Folder: folder", "worker failed"):
        assert value in result.stdout
    assert any("waiting" in line and "downloading" in line for line in result.stdout.splitlines())
    result = runner.invoke(cli.app, ["results", "run-test", "--output", "json"])
    assert result.exit_code == 0, result.output
    assert result.stdout.strip() == httpx.Response(200, json=payload).text


def test_review_and_eval_cli_send_same_request(monkeypatch):
    requests = []

    class Client:
        def post(self, path, data):
            requests.append((path, data))
            return httpx.Response(202, json={"run_id": "run-1"})

    @contextmanager
    def fake_client(_config):
        yield Client()

    monkeypatch.setattr(cli, "load_config", lambda: object())
    monkeypatch.setattr(cli, "_client", fake_client)
    for command in ("review", "eval"):
        result = CliRunner().invoke(cli.app, [command, "task-1", "--check",
                                                   "format,ngrams", "--detach"])
        assert result.exit_code == 0, result.output
        assert "RUN_ID=run-1" in result.output
    assert requests == [("/eval", {"task_id": "task-1", "checks": "format,ngrams",
                                    "mirrors": True, "model": "deepseek-flash", "harness": "codex"})] * 2


def test_eval_cli_defaults_to_oracle_nop(monkeypatch):
    requests = []

    class Client:
        def post(self, path, data):
            requests.append(data)
            return httpx.Response(202, json={"run_id": "run-2"})

    @contextmanager
    def fake_client(_config):
        yield Client()

    monkeypatch.setattr(cli, "load_config", lambda: object())
    monkeypatch.setattr(cli, "_client", fake_client)
    result = CliRunner().invoke(cli.app, ["review", "task-2", "--detach"])
    assert result.exit_code == 0, result.output
    assert requests == [{"task_id": "task-2", "checks": "oracle-nop", "mirrors": True,
                         "model": "deepseek-flash", "harness": "codex"}]


def test_review_cli_rejects_kimi_model(monkeypatch):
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
    result = CliRunner().invoke(cli.app, ["review", "task", "--check", "rubrics",
                                           "--model", "kimi-k3.1-pro", "--detach"])
    assert result.exit_code == 2, result.output
    assert not requests


def test_eval_cli_rejects_invalid_check_before_connecting(monkeypatch):
    monkeypatch.setattr(cli, "load_config", lambda: 1 / 0)
    result = CliRunner().invoke(cli.app, ["eval", "task-3", "--check", "bad"])
    assert result.exit_code == 2
    assert "invalid check" in result.output


def test_review_k8s_submits_opt_in(monkeypatch):
    class Client:
        def post(self, path, data):
            assert path == "/eval/k8s"
            assert data["k8s"] is True
            return httpx.Response(202, json={"run_id": "run-zw", "backend": "k8s"})

    @contextmanager
    def fake_client(_config):
        yield Client()

    monkeypatch.setattr(cli, "load_config", lambda: object())
    monkeypatch.setattr(cli, "_client", fake_client)
    result = CliRunner().invoke(cli.app, ["review", "task", "--k8s", "--detach"])
    assert result.exit_code == 0, result.output
    assert "RUN_ID=run-zw" in result.output


@pytest.mark.parametrize("command,path", [("review", "/eval/k8s"), ("rollout", "/rollout/k8s")])
@pytest.mark.parametrize("routing,exit_code,message", [
    ({"backend": "mixed", "requested_backend": "k8s"}, 0, "Mixed (Kubernetes and Docker)"),
    ({"backend": "docker", "requested_backend": "k8s"}, 0, "Docker (fallback)"),
    ({"backend": "docker"}, 1, "did not confirm Kubernetes routing"),
])
def test_k8s_submission_reports_run_id_and_routing(monkeypatch, command, path,
                                                   routing, exit_code, message):
    class Client:
        def post(self, endpoint, data):
            assert endpoint == path
            return httpx.Response(202, json={"run_id": "run-submitted", **routing})

    @contextmanager
    def fake_client(_config):
        yield Client()

    monkeypatch.setattr(cli, "load_config", lambda: object())
    monkeypatch.setattr(cli, "_client", fake_client)
    result = CliRunner().invoke(cli.app, [command, "batch", "--k8s", "--detach"])
    assert result.exit_code == exit_code, result.output
    assert "RUN_ID=run-submitted" in result.stdout
    assert message in result.stderr


@pytest.mark.parametrize("command,path", [
    ("review", "/eval/local"), ("eval", "/eval/local"), ("rollout", "/rollout/local"),
])
def test_local_submission_uses_dedicated_endpoint(monkeypatch, command, path):
    calls = []

    class Client:
        def post(self, endpoint, data):
            calls.append(endpoint)
            return httpx.Response(202, json={"run_id": "run-local", "backend": "docker", "local": True})

    @contextmanager
    def fake_client(_config):
        yield Client()

    monkeypatch.setattr(cli, "load_config", lambda: object())
    monkeypatch.setattr(cli, "_client", fake_client)
    runner = CliRunner()
    args = [command, "batch", "--local", "--detach"]
    result = runner.invoke(cli.app, args)
    assert result.exit_code == 0, result.output
    assert "RUN_ID=run-local" in result.stdout
    result = runner.invoke(cli.app, [*args, "--k8s"])
    assert result.exit_code == 2, result.output
    assert calls == [path]
