from contextlib import contextmanager

import httpx
import pytest
from typer.testing import CliRunner

from cosmosforge.client import cli


@pytest.mark.parametrize("command", ["review", "eval", "rollout"])
@pytest.mark.parametrize("harness,model,accepted", [
    ("pi", "deepseek-flash", True),
    ("pi", "kimi-k3.1-pro", True),
    ("codex", "deepseek-flash", True),
    ("codex", "kimi-k3.1-pro", True),
    ("claude-code", "kimi-k3.1-pro", True),
    ("claude-code", "qwen4-35b", True),
    ("pi", "qwen4-35b", True),
    ("codex", "qwen4-35b", False),
    ("claude-code", "deepseek-flash", True),
    ("claude-code", "DeepSeek-V4.1-Flash-1017", False),
    ("claude-code", "claude-sonnet-4-6", False),
    ("unknown", "kimi-k3.1-pro", False),
])
def test_harness_validation_and_submission(monkeypatch, command, harness, model, accepted):
    if command in {"review", "eval"}:
        accepted = harness == "codex" and model == "deepseek-flash"
    sent = []
    class Client:
        def post(self, path, data):
            sent.append(data)
            return httpx.Response(202, json={"run_id": "run-test"})
    @contextmanager
    def client(_):
        yield Client()
    monkeypatch.setattr(cli, "load_config", lambda: object())
    monkeypatch.setattr(cli, "_client", client)
    result = CliRunner().invoke(cli.app, [command, "task", "--harness", harness,
                                         "--model", model, "--detach"])
    assert (result.exit_code == 0) == accepted, result.output
    if accepted:
        assert sent[0]["harness"] == harness
        assert sent[0]["model"] == model
    else:
        assert not sent


def test_mixed_rollout_receipt(monkeypatch):
    def submit(request):
        return httpx.Response(202, json={
            "run_id": "run-test", "requested_backend": "k8s", "backend": "mixed",
            "model": "DeepSeek-V4.1-Flash-1214", "trial_counts": {"k8s": 8, "docker": 792},
        })

    monkeypatch.setattr(cli, "load_config", lambda: {})
    monkeypatch.setattr(cli, "_client", lambda _: httpx.Client(
        base_url="https://example.org", transport=httpx.MockTransport(submit)))
    result = CliRunner().invoke(cli.app, ["rollout", "folder", "-n", "4", "--k8s", "--detach"])
    assert result.exit_code == 0
    assert result.stdout == "RUN_ID=run-test\n"
    assert "Model: DeepSeek-V4.1-Flash-1214" in result.stderr
    assert "Planned trials: K8s 8 | Docker 792" in result.stderr
