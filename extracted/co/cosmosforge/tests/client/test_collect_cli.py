from contextlib import contextmanager

import httpx
from typer.testing import CliRunner

from cosmosforge.client import cli, config


def test_collect_sends_overrides_and_prints_path(monkeypatch):
    seen = {}
    monkeypatch.setattr(config, "load_config", lambda: None)

    def handle(request):
        import json
        seen.update(json.loads(request.content))
        assert request.url.path == "/collect"
        return httpx.Response(200, json={"path": "/mnt/oss-datasets/alice/training-prod/example"})

    @contextmanager
    def client(_):
        with httpx.Client(transport=httpx.MockTransport(handle), base_url="http://test") as conn:
            yield conn

    monkeypatch.setattr(cli, "_client", client)
    args = ["collect", "--folder", "source", "--task", "example", "--destination", "training-prod",
            "--method", "simulation", "--tag", "optics", "--tag", "physics"]
    result = CliRunner().invoke(cli.app, args)
    assert result.exit_code == 2
    assert not seen
    result = CliRunner().invoke(cli.app, [*args, "--train"])
    assert result.exit_code == 0, result.output
    assert seen["metadata"] == {"method": "simulation", "tags": ["optics", "physics"]}
    assert seen["train"] is True
    assert "/mnt/oss-datasets/alice/training-prod/example" in result.output

def test_collect_query_modes(monkeypatch):
    monkeypatch.setattr(config, "load_config", lambda: None)
    calls = []

    def handle(request):
        calls.append(request)
        assert request.url.path == "/collect/eligibility"
        if request.method == "GET":
            assert dict(request.url.params) == {"folder": "source", "show": "blocked"}
            return httpx.Response(200, json={"items": [
                {"task_id": "source/a", "status": "READY", "checks": {"ladder": {"status": "pass"}},
                 "n": 4, "mean_at_n": 0.5, "blockers": []},
                {"task_id": "source/b", "status": "BLOCKED", "checks": {},
                 "blockers": [{"message": "Missing metadata"}]},
            ]})
        return httpx.Response(200, json={
            "status": "BLOCKED", "task_id": "source/example",
            "checks": {"metadata": {"status": "blocked", "message": "Set --method"}},
        })

    @contextmanager
    def client(_):
        with httpx.Client(transport=httpx.MockTransport(handle), base_url="http://test") as conn:
            yield conn

    monkeypatch.setattr(cli, "_client", client)
    runner = CliRunner()
    listed = runner.invoke(cli.app, ["collect", "--list", "--folder", "source", "--show", "blocked"])
    assert listed.exit_code == 0, listed.output
    assert "#1" in listed.output and "#2" in listed.output
    checked = runner.invoke(cli.app, ["collect", "--check", "--folder", "source", "--task", "example"])
    assert checked.exit_code == 1
    assert "Set --method" in checked.output
    assert len(calls) == 2
