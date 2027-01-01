"""Regression coverage for the deployed 1214 route and Harbor retries."""

import asyncio
import json

import pytest
import toml

from cosmosforge.core import checks
from cosmosforge.core.environment import harbor_settings
from cosmosforge.core.k8s import jobs, review
from cosmosforge.core.k8s.model import CLIENT_KEY, model_settings, start_bridge
from cosmosforge.core.providers import cooldown
from cosmosforge.core.providers import deepseek as ds
from cosmosforge.core.report import CheckResult

LIMIT = "Check trial failed with ApiRateLimitError: exceeded retry limit, last status: 429 Too Many Requests"


@pytest.fixture(autouse=True)
def pinned(tmp_path, monkeypatch):
    monkeypatch.setenv("COSMOSFORGE_ROOT", str(tmp_path))
    monkeypatch.setenv("COSMOSFORGE_MODEL_CHANNELS", str(tmp_path / "channels.json"))
    monkeypatch.setenv("COSMOSFORGE_REVIEW_PROVIDER", "bingxing")
    monkeypatch.setenv("COSMOSFORGE_PIN_FLASH_1214", "1")
    monkeypatch.setenv("COSMOSFORGE_REVIEW_RETRIES", "2")
    monkeypatch.setenv("COSMOSFORGE_BINGXING_DEEPSEEK_BASE_URL", "https://bingxing.example")
    monkeypatch.setenv(ds.BACKUP_KEY, "bingxing-test-secret")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "official-test-secret")
    monkeypatch.delenv("COSMOSFORGE_CODEX_CONFIG", raising=False)
    monkeypatch.setattr(cooldown.time, "sleep", lambda _: None)


@pytest.mark.parametrize("stage", ["rubrics", "tbs-analyze", "trace-audit"])
@pytest.mark.parametrize("backend", ["docker", "k8s"])
def test_pinned_retry_keeps_official_route_and_journal(stage, backend, tmp_path, monkeypatch):
    from cosmosforge.core.internal_analysis import harbor

    monkeypatch.setattr(harbor, "skipped", lambda: None)
    seen = []

    def result(model):
        seen.append(model)
        if len(seen) == 1:
            return CheckResult(stage, "error", [LIMIT])
        if len(seen) == 2:
            return CheckResult(stage, "error", ["Agent HTTP 503"])
        return CheckResult(stage, "failed", ["quality verdict"])

    out = tmp_path / "out"
    if backend == "k8s":
        def run(task, output, config, cluster, attempt, harness, model, **kwargs):
            return result(model)
        monkeypatch.setattr(jobs, "rubrics", run)
        report = review._evaluate("alice", "task", tmp_path, out, [stage], {}, {}, "codex", ds.ROLLOUT)
        check = report.checks[0]
    else:
        def run(task, output, *, model, **kwargs):
            return result(harbor_settings.review_settings(output, model=model)["model"])
        monkeypatch.setattr(checks, "_rubrics", run)
        results, _ = checks.evaluate(tmp_path, out, [stage], model=ds.PRIMARY)
        check = results[0]

    assert seen == [ds.ROLLOUT, ds.PRIMARY, ds.PRIMARY]
    assert check.status == "failed"
    attempts = json.loads((out / f"{stage}-attempts.json").read_text())
    assert [a["provider"] for a in attempts] == ["bingxing", "deepseek", "deepseek"]
    assert [a["model"] for a in attempts] == seen
    assert "test-secret" not in json.dumps(attempts)


def test_pinned_bridge_uses_official_key_only_for_review_fallback(tmp_path):
    config = {"model_bridge": {"image": "trusted"}}
    spec, bridge = model_settings(config, tmp_path, "codex", ds.PRIMARY, route_resolved=True)
    assert bridge["model"] == spec["model"] == ds.PRIMARY
    assert spec["env"] == {"DEEPSEEK_API_KEY": CLIENT_KEY}
    assert "test-secret" not in json.dumps([spec, bridge])
    uploads = []

    async def call(args, **kwargs):
        if "data" in kwargs:
            uploads.append(json.loads(kwargs["data"])["settings"])
        return 0, b"", b""

    asyncio.run(start_bridge(call, "pod", bridge))
    assert uploads[0]["key"] == "official-test-secret"
    assert "upstream_base" not in uploads[0]
    docker = harbor_settings.review_settings(tmp_path, model=ds.PRIMARY)
    assert toml.load(docker["agent_kwargs"]["config"])["model_provider"] == "deepseek"
    assert model_settings(config, tmp_path, "codex", ds.PRIMARY)[0]["model"] == ds.ROLLOUT
    assert harbor_settings.rollout_settings(tmp_path, model=ds.PRIMARY)["model"] == ds.ROLLOUT


def test_new_review_bypasses_cooling_provider_then_returns(monkeypatch):
    monkeypatch.setattr(cooldown.time, "time", lambda: 100)
    assert ds.finish_attempt(ds.ROLLOUT, "codex", CheckResult("rubrics", "error", [LIMIT]),
                             backend="k8s") == ds.PRIMARY
    assert cooldown.remaining(ds.ROLLOUT) == 120
    for alias in (ds.PRIMARY, ds.BACKUP, ds.ROLLOUT):
        assert ds.initial_model(alias, "codex") == ds.PRIMARY
        assert harbor_settings.resolve_rollout_model("codex", alias) == ds.ROLLOUT
    assert ds.initial_model(ds.PRIMARY, "pi") == ds.ROLLOUT
    assert ds.initial_model("kimi-k3.1-pro", "codex") == "kimi-k3.1-pro"
    monkeypatch.setenv("COSMOSFORGE_REVIEW_RETRIES", "0")
    assert ds.initial_model(ds.PRIMARY, "codex") == ds.ROLLOUT
    assert ds.finish_attempt(ds.ROLLOUT, "codex", CheckResult("rubrics", "error", [LIMIT]),
                             backend="k8s") == ds.ROLLOUT
    monkeypatch.setenv("COSMOSFORGE_REVIEW_RETRIES", "2")
    cooldown.observe(ds.PRIMARY, CheckResult("rubrics", "error", [LIMIT]))
    assert ds.initial_model(ds.PRIMARY, "codex") == ds.ROLLOUT
    monkeypatch.setattr(cooldown.time, "time", lambda: 221)
    assert ds.initial_model(ds.PRIMARY, "codex") == ds.ROLLOUT


@pytest.mark.parametrize("message", ["ApiRateLimitError", "Agent HTTP 429", "status: 429", "Too Many Requests"])
def test_missing_key_and_disabled_backend_are_respected(tmp_path, monkeypatch, message):
    error = CheckResult("rubrics", "error", [message])
    (tmp_path / "channels.json").write_text(json.dumps({ds.PRIMARY: {"k8s": {"available": False}}}))
    assert ds.next_model(ds.ROLLOUT, error, backend="k8s") == ds.ROLLOUT
    assert ds.finish_attempt(ds.ROLLOUT, "codex", error, backend="docker") == ds.PRIMARY
    assert ds.initial_model(ds.PRIMARY, "codex", backend="k8s") == ds.ROLLOUT
    monkeypatch.setenv("DEEPSEEK_API_KEY", " ")
    assert ds.initial_model(ds.PRIMARY, "codex") == ds.ROLLOUT
    assert ds.next_model(ds.ROLLOUT, error) == ds.ROLLOUT


@pytest.mark.parametrize("status,message", [
    ("failed", LIMIT), ("passed", LIMIT), ("error", "image pull: HTTP 429"),
    ("error", "Agent HTTP 401"), ("error", "Agent HTTP 503"), ("error", "invalid rubric"),
])
def test_unrelated_errors_do_not_open_circuit(status, message):
    result = CheckResult("rubrics", status, [message])
    assert ds.finish_attempt(ds.ROLLOUT, "codex", result, backend="k8s") == ds.ROLLOUT
    assert cooldown.remaining(ds.ROLLOUT) == 0
