"""Deployment-level routing for both model protocols and Harbor retry paths."""

import subprocess
import asyncio
import json
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from typer.testing import CliRunner

from cosmosforge.core import rollout
from cosmosforge.core.k8s import jobs, review
from cosmosforge.core.k8s.model import model_settings, start_bridge
from cosmosforge.core.providers import cooldown, deepseek_config
from cosmosforge.core.providers import deepseek as ds
from cosmosforge.core.report import CheckResult
from cosmosforge.server.cli import app


@pytest.fixture(autouse=True)
def configured(tmp_path, monkeypatch):
    monkeypatch.setenv("COSMOSFORGE_ROOT", str(tmp_path))
    monkeypatch.setenv("COSMOSFORGE_MODEL_CHANNELS", str(tmp_path / "channels.json"))
    monkeypatch.setenv("COSMOSFORGE_PIN_FLASH_1214", "1")
    monkeypatch.setenv("COSMOSFORGE_REVIEW_PROVIDER", "bingxing")
    monkeypatch.setenv("COSMOSFORGE_REVIEW_RETRIES", "2")
    monkeypatch.delenv("COSMOSFORGE_DEEPSEEK_CONFIG", raising=False)
    monkeypatch.setenv("COSMOSFORGE_BINGXING_DEEPSEEK_BASE_URL", "https://bingxing.example/v1")
    monkeypatch.setenv(ds.BACKUP_KEY, "alternate-test-secret")
    monkeypatch.setenv(ds.OFFICIAL_KEY, "official-test-secret")
    monkeypatch.setattr(cooldown.time, "sleep", lambda _: None)
    deepseek_config.save({"review": "deepseek", "rollout": "deepseek"})


def test_switch_both_and_individual_routes_without_restart():
    cli = CliRunner()
    assert cli.invoke(app, ["deepseek-provider", "bingxing"]).exit_code == 0
    assert ds.initial_model(ds.PRIMARY, "codex") == ds.ROLLOUT
    assert ds.configured_route("DeepSeek-V4.1-Flash-1214", "rollout", "k8s") == ds.Route(
        "DeepSeek-V4.1-Flash-1214-YC", "deepseek-flash")
    assert ds.admission_model(ds.PRIMARY, "rollout") == ds.ROLLOUT
    assert cli.invoke(app, ["deepseek-provider", "--review", "deepseek"]).exit_code == 0
    assert ds.initial_model(ds.ROLLOUT, "codex") == ds.PRIMARY
    assert ds.admission_model(ds.PRIMARY, "rollout") == ds.ROLLOUT
    assert cli.invoke(app, ["deepseek-provider", "--rollout", "invalid"]).exit_code != 0
    assert deepseek_config.load() == {"review": "deepseek", "rollout": "bingxing"}
    assert cli.invoke(app, ["deepseek-provider", "deepseek"]).exit_code == 0
    assert ds.admission_model(ds.ROLLOUT, "rollout") == ds.PRIMARY


@pytest.mark.parametrize("data", ['{', '[]', '{}', '{"rollout":"deepseek","review":"bad"}',
                                  '{"review":"deepseek","rollout":"deepseek","key":"invalid"}'])
def test_invalid_configuration_does_not_affect_other_models(data):
    deepseek_config.config_path().write_text(data)
    with pytest.raises(ValueError):
        ds.admission_model(ds.ROLLOUT, "rollout")
    assert ds.admission_model("kimi-k3.1-pro", "review") == "kimi-k3.1-pro"
    assert ds.configured_route("qwen4-35b", "rollout", "k8s") is None


def test_explicit_missing_config_and_disabled_channels(tmp_path, monkeypatch):
    monkeypatch.setenv("COSMOSFORGE_DEEPSEEK_CONFIG", str(tmp_path / "explicit.json"))
    with pytest.raises(ValueError, match="missing"):
        ds.configured_route(ds.PRIMARY, "review", "k8s")
    deepseek_config.save({"review": "deepseek", "rollout": "bingxing"})
    (tmp_path / "channels.json").write_text(json.dumps({ds.PRIMARY: {"k8s": {"available": False}}}))
    with pytest.raises(ValueError, match="unavailable"):
        ds.configured_route(ds.PRIMARY, "review", "k8s")
    assert ds.configured_route(ds.PRIMARY, "rollout", "k8s").fallback is None
    assert ds.configured_route(ds.PRIMARY, "review", "docker").model == ds.PRIMARY
    monkeypatch.delenv(ds.OFFICIAL_KEY)
    with pytest.raises(ValueError, match="DEEPSEEK_API_KEY"):
        ds.configured_route(ds.PRIMARY, "review", "docker")


@pytest.mark.parametrize("harness", ["codex", "pi", "claude-code"])
@pytest.mark.parametrize("preferred", ["deepseek", "bingxing"])
def test_ack_bridge_provider_and_credentials(tmp_path, harness, preferred):
    deepseek_config.save({"review": "deepseek", "rollout": preferred})
    route = ds.configured_route(ds.ROLLOUT, "rollout", "k8s")
    spec, bridge = model_settings({"model_bridge": {"image": "trusted"}}, tmp_path, harness,
                                  route.model, route_resolved=True)
    assert ds.provider(bridge["model"]) == preferred
    assert "test-secret" not in json.dumps([spec, bridge])
    sent = []

    async def call(args, **kwargs):
        if "data" in kwargs:
            sent.append(json.loads(kwargs["data"])["settings"])
        return 0, b"", b""

    asyncio.run(start_bridge(call, "pod", bridge))
    msg = sent[0]
    assert bool(msg.get("messages_proxy")) == (harness == "claude-code")
    if preferred == "bingxing":
        assert msg["key"] == "alternate-test-secret"
        assert msg["upstream_base"] == "https://bingxing.example/v1"
    else:
        assert msg["key"] == "official-test-secret"
        if harness == "claude-code":
            assert msg["upstream_base"] == "https://api.deepseek.com/anthropic/v1"
            assert msg["upstream_model"] == ds.PRIMARY
        else:
            assert "upstream_base" not in msg


@pytest.mark.parametrize("first,second", [(ds.PRIMARY, ds.ROLLOUT), (ds.ROLLOUT, ds.PRIMARY)])
def test_review_sticky_across_config_edits_and_cooldown_expiry(first, second, tmp_path, monkeypatch):
    deepseek_config.save({"review": ds.provider(first), "rollout": "deepseek"})
    clock = [1000]
    monkeypatch.setattr(cooldown.time, "time", lambda: clock[0])
    calls = []

    def run(task, output, config, cluster, attempt, harness, model, **kwargs):
        calls.append(model)
        if len(calls) == 1:
            deepseek_config.save({"review": ds.provider(second), "rollout": "deepseek"})
            return CheckResult("rubrics", "error", ["ApiRateLimitError status 429"])
        if len(calls) == 2:
            clock[0] += 121
            deepseek_config.save({"review": ds.provider(first), "rollout": "deepseek"})
            assert ds.initial_model(ds.PRIMARY, "codex") == first
            return CheckResult("rubrics", "error", ["Agent HTTP 503"])
        return CheckResult("rubrics", "passed")

    monkeypatch.setattr(jobs, "rubrics", run)
    report = review._evaluate("alice", "task", tmp_path, tmp_path / "out",
                              ["rubrics"], {}, {}, "codex", ds.ROLLOUT)
    assert calls == [first, second, second]
    assert report.checks[0].status == "passed"


@pytest.mark.parametrize("first,second", [(ds.PRIMARY, ds.ROLLOUT), (ds.ROLLOUT, ds.PRIMARY)])
def test_docker_rollout_retry_rebuilds_bridge_and_preserves_completed_trial(first, second, tmp_path, monkeypatch):
    deepseek_config.save({"review": "deepseek", "rollout": ds.provider(first)})
    task = tmp_path / "task"
    task.mkdir()
    (task / "task.toml").write_text('schema_version = "1.4"\n')
    bridges, models = [], []

    def make_bridge(model, token, socket):
        bridges.append(model)
        return nullcontext(f"http://127.0.0.1:{8000+len(bridges)}")

    def run(cmd, **kw):
        data = yaml.safe_load(Path(cmd[cmd.index("-c") + 1]).read_text())
        assert "test-secret" not in str(data)
        models.append(data["agents"][0]["model_name"])
        assert data["agents"][0]["env"]["ANTHROPIC_BASE_URL"].endswith(str(8000+len(bridges)))
        return SimpleNamespace(returncode=0, stderr="")

    def result(task_id, job, n, settings, proc):
        error = ["Agent HTTP 429", "Agent HTTP 503", None][len(models) - 1]
        assert settings["model"] == models[-1]
        trials = [{"index": 1, "reward": None if error else 1, "error": error}]
        if n == 2:
            trials.append({"index": 2, "reward": 0, "error": None})
        return {"trials": trials, "error": error}

    monkeypatch.setattr(rollout, "_messages_bridge", make_bridge)
    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(rollout, "rollout_result", result)
    report = rollout.run_rollout("task", task, tmp_path / "job", 2)
    assert models == bridges == [first, second, second]
    assert [a["model"] for a in report["trials"][0]["attempts"]] == models
    assert report["trials"][1]["model"] == first
    assert report["mean_at_n"] == 0.5 and report["model"] == "mixed"


@pytest.mark.parametrize("harness", ["claude-code", "codex", "pi"])
def test_ack_rollout_retry_freezes_route_and_remaps_agent_and_bridge(tmp_path, monkeypatch, harness):
    task = tmp_path / "task"
    task.mkdir()
    (task / "task.toml").write_text('schema_version = "1.4"\n')
    output = tmp_path / "out"
    cluster = {"model_bridge": {"image": "trusted"}, "namespace": "demo",
               "kubeconfig": str(tmp_path / "kube")}
    monkeypatch.setattr(jobs, "settings", lambda: cluster)
    monkeypatch.setattr(jobs, "task_images", lambda *args: {"agent": "test"})
    monkeypatch.setattr(jobs, "stage_harbor_task", lambda *a, **kw: task)
    models = []

    def run(cmd, **kwargs):
        data = yaml.safe_load(Path(cmd[cmd.index("-c") + 1]).read_text())
        bridge = data["environment"]["kwargs"]["model_bridge"]
        agent = data["agents"][0]
        assert bridge["model"] == agent["model_name"]
        assert "test-secret" not in str(data)
        models.append(bridge["model"])
        if len(models) == 1:
            deepseek_config.save({"review": "bingxing", "rollout": "bingxing"})
        if harness == "codex":
            assert agent["kwargs"]["config"]["model_provider"] == ds.provider(bridge["model"])
        return SimpleNamespace(returncode=0, stderr="")

    def result(task_id, job, n, settings, proc):
        error = ["Agent HTTP 429", "Agent HTTP 503", None][len(models) - 1]
        assert settings["model"] == models[-1]
        return {"trials": [{"index": 1, "reward": None if error else 1, "error": error}], "error": error}

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(rollout, "rollout_result", result)
    report = jobs.rollout("alice", "task", task, output, 1, harness, ds.ROLLOUT)
    assert models == [ds.PRIMARY, ds.ROLLOUT, ds.ROLLOUT]
    assert report["model"] == ds.ROLLOUT and report["mean_at_n"] == 1
    assert [a["provider"] for a in report["trials"][0]["attempts"]] == ["deepseek", "bingxing", "bingxing"]


def test_official_only_and_cooldown_across_workloads(monkeypatch):
    error = CheckResult("rubrics", "error", ["ApiRateLimitError status 429"])
    monkeypatch.setattr(cooldown.time, "time", lambda: 1000)
    selected, route = ds.review_route(ds.ROLLOUT, "codex", backend="k8s")
    assert ds.finish_attempt(selected, "codex", error, backend="k8s", route=route) == ds.ROLLOUT
    started = ds.configured_route(ds.PRIMARY, "rollout", "k8s")
    assert started.model == ds.ROLLOUT and started.fallback is None
    monkeypatch.setattr(cooldown.time, "time", lambda: 1121)
    assert started.after(started.model, "Agent HTTP 429") == ds.ROLLOUT
    monkeypatch.delenv(ds.BACKUP_KEY)
    current = ds.configured_route(ds.ROLLOUT, "rollout", "k8s")
    assert current.model == ds.PRIMARY and current.fallback is None


@pytest.mark.parametrize("model", [ds.PRIMARY, ds.ROLLOUT])
def test_offline_uses_same_messages_endpoint_as_docker(monkeypatch, model):
    from cosmosforge.core.k8s.offline import relay

    seen = []

    def build(key, **kwargs):
        seen.append((key, kwargs))
        return object()

    for mod in (rollout, relay):
        monkeypatch.setattr(mod, "_claude_app", build)
        monkeypatch.setattr(mod, "serve_bridge", lambda *a, **kw: nullcontext("local"))

    with relay.model_socket({"model": model, "harness": "claude-code"}, "client"):
        pass
    with rollout._messages_bridge(model, "client", None):
        pass
    assert seen[0] == seen[1]
    assert seen[0][1]["upstream_model"] == model
    assert seen[0][1]["upstream_base"] == ds.messages_settings(model)[1]


@pytest.mark.parametrize("reward", [0, 1])
@pytest.mark.parametrize("persistent", [False, True])
def test_scored_429_switches_even_without_shared_budget(tmp_path, monkeypatch, reward, persistent):
    from cosmosforge.core.rollouts import retry

    deepseek_config.save({"review": "deepseek", "rollout": "bingxing"})
    route = ds.configured_route(ds.ROLLOUT, "rollout", "k8s")
    seen = []

    def result(task, job, n, settings, proc):
        seen.append(settings["model"])
        trial = {"index": 1, "reward": reward, "error": None}
        if len(seen) == 1 or persistent:
            trial.update(agent_error="UnknownApiError",
                         agent_error_detail="API Error: Request rejected (429) · concurrency_limit_exceeded")
        return {"trials": [trial], "error": None}

    proc = SimpleNamespace(returncode=0)
    monkeypatch.setattr(rollout, "rollout_result", result)
    monkeypatch.setattr(retry, "run_job", lambda *args, **kw: proc)
    report = retry.recover("task", tmp_path, 1, {"model": route.model}, {"job_name": "job"},
                           proc, 50, route=route, reserve_retry=lambda limit, **kw: kw.get("failover"),
                           retry_setup=lambda payload, model: nullcontext({"model": model}))
    assert seen == [ds.ROLLOUT, ds.PRIMARY]
    assert report["failovers_used"] == 1 and report["retries_used"] == 0
    assert report["trials"][0]["attempts"][0]["verifier_reward"] == reward
    assert report["mean_at_n"] == (None if persistent else reward)
    assert bool(report["error"]) == persistent
    assert cooldown.remaining(ds.ROLLOUT) > 0


@pytest.mark.parametrize("available", [False, True])
def test_preemptive_bingxing_limit(tmp_path, monkeypatch, available):
    from cosmosforge.server.queue.admission import providers

    deepseek_config.save({"review": "bingxing", "rollout": "bingxing"})
    monkeypatch.setenv("COSMOSFORGE_PROVIDER_ATTEMPT", "current")
    monkeypatch.setenv("COSMOSFORGE_BINGXING_CONCURRENCY", "64")
    monkeypatch.setattr(providers, "reserve", lambda attempt, preferred, options:
                        ds.ROLLOUT if available else ds.PRIMARY)
    for workload in ("review", "rollout"):
        route = ds.configured_route(ds.ROLLOUT, workload, "k8s")
        assert route == ds.Route(ds.ROLLOUT if available else ds.PRIMARY, attempt="current")
