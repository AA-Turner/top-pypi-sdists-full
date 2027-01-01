import asyncio
import json

import pytest

from cosmosforge.core.providers import deepseek
from cosmosforge.core.report import CheckResult


@pytest.fixture
def configured(monkeypatch):
    monkeypatch.setenv("COSMOSFORGE_REVIEW_PROVIDER", "deepseek")
    monkeypatch.setenv(deepseek.BACKUP_KEY, "backup-test-secret")
    monkeypatch.setenv("COSMOSFORGE_BINGXING_DEEPSEEK_BASE_URL", "http://backup.example/")


@pytest.mark.parametrize("message", [
    "codex exec: We’re currently experiencing high demand",
    "Agent failed with HTTP 429", "Agent stream disconnected",
    "Agent ReadTimeout", "Agent HTTP 503",
])
def test_transient_inference_switches(configured, message):
    result = CheckResult("rubrics", "error", [message])
    assert deepseek.next_model(deepseek.PRIMARY, result) == deepseek.BACKUP


@pytest.mark.parametrize("status,message", [
    ("failed", "high demand"), ("passed", "high demand"),
    ("error", "Docker build timed out"), ("error", "Agent image build timed out"), ("error", "Agent invalid API key HTTP 401"),
    ("error", "Agent context length exceeded"), ("error", "Invalid rubric JSON"),
    ("error", "Agent failed with HTTP 403"),
    ("error", "Agent failed with HTTP 402 Payment Required"),
])
def test_verdicts_and_unrelated_failures_do_not_switch(configured, status, message):
    assert deepseek.next_model(deepseek.PRIMARY, CheckResult("rubrics", status, [message])) == deepseek.PRIMARY


def test_backup_is_sticky_and_missing_key_preserves_primary(configured, monkeypatch):
    result = CheckResult("rubrics", "error", ["Agent high demand"])
    assert deepseek.next_model(deepseek.BACKUP, result) == deepseek.BACKUP
    monkeypatch.delenv(deepseek.BACKUP_KEY)
    assert deepseek.next_model(deepseek.PRIMARY, result) == deepseek.PRIMARY


@pytest.mark.parametrize("preferred", ["deepseek", "bingxing"])
def test_docker_retry_uses_backup_and_records_evidence(configured, tmp_path, monkeypatch, preferred):
    monkeypatch.setenv("COSMOSFORGE_REVIEW_PROVIDER", preferred)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "official-test-secret")
    expected = [deepseek.PRIMARY, deepseek.BACKUP]
    providers = ["deepseek", "bingxing"]
    if preferred == "bingxing":
        expected.reverse()
        providers.reverse()
    from cosmosforge.core import checks
    calls = []
    def run(*args, model, **kwargs):
        calls.append(model)
        return CheckResult("rubrics", "error" if len(calls) == 1 else "failed",
                           ["Agent high demand"] if len(calls) == 1 else [])
    monkeypatch.setattr(checks, "_rubrics", run)
    monkeypatch.setattr(checks.time, "sleep", lambda _: None)
    monkeypatch.setenv("COSMOSFORGE_REVIEW_RETRIES", "2")
    result, _ = checks.evaluate(tmp_path, tmp_path / "jobs", ["rubrics"])
    assert calls == expected
    assert result[0].status == "failed"
    assert [a["provider"] for a in result[0].attempts] == providers
    assert [a["model"] for a in result[0].attempts] == calls


def test_backup_config_contains_no_secret(configured, tmp_path):
    from cosmosforge.core.environment.harbor_settings import rollout_settings
    settings = rollout_settings(tmp_path, model=deepseek.BACKUP)
    config = __import__("toml").load(settings["kwargs"]["config"])
    assert config["model_providers"]["bingxing"]["base_url"] == "http://backup.example/v1"
    assert config["model_providers"]["bingxing"]["env_key"] == deepseek.BACKUP_KEY
    assert "backup-test-secret" not in str(settings) + str(config)


def test_kubernetes_bridge_gets_backup_key_and_endpoint(configured, tmp_path):
    from cosmosforge.core.k8s.model import model_settings, start_bridge
    spec, bridge = model_settings({"model_bridge": {"image": "trusted"}},
                                  tmp_path, "codex", deepseek.BACKUP)
    assert "backup-test-secret" not in str(spec) + str(bridge)
    calls = []
    async def call(args, **kwargs):
        calls.append(kwargs)
        return 0, "", ""
    asyncio.run(start_bridge(call, "pod", bridge))
    envelope = json.loads(calls[0]["data"])
    assert envelope["settings"]["upstream_base"] == "http://backup.example/v1"
    assert envelope["settings"]["key"] == "backup-test-secret"
    compile(envelope["script"], "bridge", "exec")


@pytest.mark.parametrize("url", ["", "file:///tmp/key", "https://user:pass@host", "https://host?key=x"])
def test_invalid_endpoint_fails_closed(configured, monkeypatch, url):
    monkeypatch.setenv("COSMOSFORGE_BINGXING_DEEPSEEK_BASE_URL", url)
    with pytest.raises(ValueError):
        deepseek.backup_configured()


@pytest.mark.parametrize("message", [
    "codex exec: high demand",
    "unexpected status 402 Payment Required: Insufficient Balance, url: http://127.0.0.1:18081/v1/responses",
])
@pytest.mark.parametrize("preferred", ["deepseek", "bingxing"])
def test_kubernetes_review_switches_and_retains_first_trace(configured, tmp_path, monkeypatch, message, preferred):
    monkeypatch.setenv("COSMOSFORGE_REVIEW_PROVIDER", preferred)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "official-test-secret")
    expected = [deepseek.PRIMARY, deepseek.BACKUP]
    providers = ["deepseek", "bingxing"]
    if preferred == "bingxing":
        expected.reverse()
        providers.reverse()
    from cosmosforge.core.k8s import jobs, review
    seen = []
    def run(task, output, config, cluster, attempt, harness, model):
        seen.append(model)
        return CheckResult("rubrics", "error" if len(seen) == 1 else "passed",
                           [message] if len(seen) == 1 else [],
                           artifacts=str(output))
    monkeypatch.setattr(jobs, "rubrics", run)
    monkeypatch.setattr(review.time, "sleep", lambda _: None)
    monkeypatch.setenv("COSMOSFORGE_REVIEW_RETRIES", "2")
    report = review._evaluate("alice", "task", tmp_path, tmp_path / "out",
                              ["rubrics"], {}, {}, "codex", deepseek.PRIMARY)
    assert seen == expected
    check = report.checks[0]
    assert check.status == "passed"
    assert [a["provider"] for a in check.attempts] == providers
    assert [a["status"] for a in check.attempts] == ["error", "passed"]
    assert all(__import__("pathlib").Path(a["report"]).is_file() for a in check.attempts)


def test_bingxing_first_stays_on_fallback_and_requires_credentials(configured, monkeypatch):
    monkeypatch.setenv("COSMOSFORGE_REVIEW_PROVIDER", "bingxing")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "official-test-secret")
    result = CheckResult("rubrics", "error", ["Agent HTTP 503"])
    assert deepseek.initial_model(deepseek.PRIMARY, "codex") == deepseek.BACKUP
    assert deepseek.initial_model("other-model", "codex") == "other-model"
    assert deepseek.initial_model(deepseek.PRIMARY, "pi") == deepseek.PRIMARY
    assert deepseek.next_model(deepseek.BACKUP, result) == deepseek.PRIMARY
    assert deepseek.next_model(deepseek.PRIMARY, result) == deepseek.PRIMARY
    monkeypatch.delenv("DEEPSEEK_API_KEY")
    assert deepseek.next_model(deepseek.BACKUP, result) == deepseek.BACKUP
    monkeypatch.delenv(deepseek.BACKUP_KEY)
    with pytest.raises(ValueError, match="BINGXING_DEEPSEEK_API_KEY"):
        deepseek.initial_model(deepseek.PRIMARY, "codex")


@pytest.mark.parametrize("status,message", [
    ("failed", "high demand"), ("passed", "high demand"),
    ("error", "Agent image build timed out"), ("error", "Agent HTTP 401"),
])
def test_bingxing_does_not_switch_for_verdicts_or_unrelated_errors(configured, monkeypatch, status, message):
    monkeypatch.setenv("COSMOSFORGE_REVIEW_PROVIDER", "bingxing")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "official-test-secret")
    assert deepseek.next_model(deepseek.BACKUP, CheckResult("rubrics", status, [message])) == deepseek.BACKUP
