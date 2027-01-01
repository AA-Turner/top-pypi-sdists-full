"""Harbor rollout configuration, metrics, and trace references."""

from pathlib import Path
from contextlib import nullcontext
import subprocess
import json
from types import SimpleNamespace

import yaml

from cosmosforge.core import rollout
from cosmosforge.core.environment.harbor_settings import docker_overlays, rollout_settings


def test_rollout_uses_codex_and_reports_complete_trials(tmp_path, monkeypatch):
    task = tmp_path / "task"
    task.mkdir()
    (task / "task.toml").write_text('schema_version = "1.4"\n')
    config = tmp_path / "ds.toml"
    config.write_text('model = "deepseek-flash"\n')
    overlay = tmp_path / "compose.yaml"
    overlay.write_text("networks: {}\n")
    monkeypatch.setenv("COSMOSFORGE_CODEX_CONFIG", str(config))
    monkeypatch.setenv("COSMOSFORGE_DOCKER_COMPOSE_OVERLAY", str(overlay))

    def fake_run(command, **kwargs):
        job_dir = tmp_path / "jobs" / "cosmosforge-rollout"
        for index in range(2):
            trial = job_dir / f"trial-{index}"
            (trial / "agent").mkdir(parents=True)
            (trial / "result.json").write_text(str(index))
            trace = {"steps": [{"source": "user"}, {"source": "agent"},
                               {"source": "agent", "is_copied_context": True}],
                     "final_metrics": {"total_cost_usd": 0.001}}
            (trial / "agent" / "trajectory.json").write_text(json.dumps(trace) if index == 0 else "{")
        data = yaml.safe_load((tmp_path / "jobs" / "job-config.yaml").read_text())
        assert data["agents"][0] == {"name": "codex", "model_name": "deepseek-flash",
                                      "kwargs": {"config": str(config)},
                                      "override_timeout_sec": 7200, "env": {}}
        assert data["n_attempts"] == 2
        assert str(overlay) in data["environment"]["kwargs"]["extra_docker_compose"]
        assert kwargs["timeout"] > 2 * 7200
        return SimpleNamespace(returncode=0, stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    from harbor.models.trial.result import TrialResult
    from harbor.models.agent.context import AgentContext
    monkeypatch.setattr(TrialResult, "model_validate_json", lambda text:
        SimpleNamespace(verifier_result=SimpleNamespace(rewards={"reward": float(text)}),
                        agent_result=AgentContext(n_input_tokens=100, n_cache_tokens=0),
                        exception_info=None))
    report = rollout.run_rollout("default/task", task, tmp_path / "jobs", 2, harness="codex")
    assert report["best_at_n"] == 1.0
    assert report["mean_at_n"] == 0.5
    assert report["pass_at_n"] == 1
    assert report["passed"]
    assert all(Path(trial["trace"]).is_file() for trial in report["trials"])
    assert report["trials"][0]["agent_usage"] == {
        "input_tokens": 100, "cached_input_tokens": 0, "cost_usd": 0.001, "steps": 1}
    assert report["trials"][1]["agent_usage"] == {"input_tokens": 100, "cached_input_tokens": 0}


def test_missing_trial_has_no_metrics(tmp_path, monkeypatch):
    task = tmp_path / "task"
    task.mkdir()
    (task / "task.toml").write_text('schema_version = "1.4"\n')
    monkeypatch.setenv("METTO_KIMI_API_KEY", "test-key")
    monkeypatch.delenv("COSMOSFORGE_DOCKER_COMPOSE_OVERLAY", raising=False)
    def fake_proxy(*, anthropic, unix_socket):
        assert anthropic
        assert unix_socket is None
        return nullcontext("http://172.17.0.1:43001")

    monkeypatch.setattr(rollout, "metto_proxy", fake_proxy)
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs:
                        SimpleNamespace(returncode=1, stderr="failed"))
    report = rollout.run_rollout("task", task, tmp_path / "jobs", 3, model="kimi-k3.1-pro")
    agent = yaml.safe_load((tmp_path / "jobs/job-config.yaml").read_text())["agents"][0]
    assert (agent["name"], agent["model_name"]) == ("claude-code", "kimi-k3.1-pro")
    assert report["mean_at_n"] is None
    assert report["pass_at_n"] is None
    assert "0/3 complete" in report["error"]


def test_rollout_keeps_exact_trajectory_for_training_after_discarding_raw_logs(tmp_path, monkeypatch):
    from harbor.models.trial.result import TrialResult

    from cosmosforge.server.collect.bundle import convert_trial

    job = tmp_path / "cosmosforge-rollout-retry-1"
    trial = job / "trial"
    agent = trial / "agent"
    (agent / "sessions").mkdir(parents=True)
    (agent / "sessions/raw.jsonl").write_text('{"message":"original session"}\n')
    stream = (
        '{"type":"system","subtype":"thinking_tokens","estimated_tokens":1}\n'
        '{"type":"result","usage":{"input_tokens":10,"output_tokens":4,'
        '"cache_read_input_tokens":6,"cache_creation_input_tokens":2},"total_cost_usd":0.5}\n'
    )
    (agent / "claude-code.txt").write_text(stream)
    (agent / "claude-code.partial.jsonl").hardlink_to(agent / "claude-code.txt")
    steps = [
        {"step_id": 1, "source": "user", "message": "instruction"},
        {"step_id": 2, "source": "agent", "message": "answer", "reasoning_content": "reasoning",
         "tool_calls": [{"tool_call_id": "call", "function_name": "read", "arguments": {"file": "out"}}],
         "observation": {"results": [{"source_call_id": "call", "content": "output"}]}},
    ]
    trace = agent / "trajectory.json"
    original = json.dumps({"steps": steps}, indent=2).encode()
    trace.write_bytes(original)
    (trial / "result.json").write_text(json.dumps({
        "started_at": "2026-12-17T01:00:00Z", "finished_at": "2026-12-17T01:01:00Z",
    }))
    verifier = trial / "verifier"
    verifier.mkdir()
    (verifier / "reward.txt").write_text("1")
    (verifier / "ctrf.json").write_text('{"results":{"summary":{"tests":1}}}')
    monkeypatch.setattr(TrialResult, "model_validate_json", lambda _:
        SimpleNamespace(verifier_result=SimpleNamespace(rewards={"reward": 1.0}),
                        agent_result=None, exception_info=None))
    report = rollout.rollout_result("task", job, 1, {"harness": "claude-code", "model": "kimi"},
                                    SimpleNamespace(returncode=0, stderr=""))
    entry = report["trials"][0]
    assert entry["trace"] == str(trace)
    assert "partial_trace" not in entry
    assert entry["agent_usage"] == {"input_tokens": 18, "output_tokens": 4,
                                    "cached_input_tokens": 6, "cost_usd": 0.5, "steps": 1}
    assert list(agent.iterdir()) == [trace]
    assert trace.read_bytes() == original
    package = tmp_path / "package"
    convert_trial(package, tmp_path, report, entry, [])
    assert [json.loads(line) for line in
            (package / "run1/trajectory.jsonl").read_text().splitlines()] == steps


def test_retry_retains_an_incomplete_checkpoint_in_the_first_attempt(tmp_path, monkeypatch):
    from harbor.models.trial.result import TrialResult

    from cosmosforge.core.agent_usage import PARTIAL_CLAUDE_LOG
    from cosmosforge.core.rollouts.retry import recover
    from cosmosforge.core.rollouts.trace import clean_attempt

    first = tmp_path / "cosmosforge-rollout/trial"
    agent = first / "agent"
    agent.mkdir(parents=True)
    checkpoint = agent / PARTIAL_CLAUDE_LOG
    original = b'{"type":"assistant","message":{"id":"a"}}\n{"type":'
    checkpoint.write_bytes(original)
    (agent / "trajectory.json").write_text('{"steps": [')
    (agent / "claude-code.txt").write_text("interrupted log transfer")
    (first / "result.json").write_text('0')
    monkeypatch.setattr(TrialResult, "model_validate_json", lambda value:
        SimpleNamespace(verifier_result=SimpleNamespace(rewards={"reward": int(value)}),
                        agent_result=None, exception_info=None))
    proc = SimpleNamespace(returncode=0, stderr="")

    def run(*args, **kwargs):
        trial = tmp_path / "cosmosforge-rollout-retry-1/trial"
        trace = trial / "agent/trajectory.json"
        trace.parent.mkdir(parents=True)
        trace.write_text('{"steps":[]}')
        (trial / "result.json").write_text('1')
        return proc

    monkeypatch.setattr(subprocess, "run", run)
    report = recover("task", tmp_path, 1, {"harness": "claude-code", "model": "flash"},
                     {"job_name": "cosmosforge-rollout"}, proc, 60)
    clean_attempt(tmp_path)

    entry = report["trials"][0]
    assert entry["reward"] == 1
    assert report["partial_retries_used"] == 1
    assert Path(entry["trace"]).name == "trajectory.json"
    assert "partial_trace" not in entry
    first_attempt = entry["attempts"][0]
    assert first_attempt["trace"] is None
    assert first_attempt["partial_trace"] == str(checkpoint)
    assert first_attempt["agent_usage"] == {"steps": 1, "partial": True}
    assert checkpoint.read_bytes() == original
    assert not (agent / "claude-code.txt").exists()


def test_cleanup_retains_checkpoint_without_a_trial_result(tmp_path):
    from cosmosforge.core.agent_usage import PARTIAL_CLAUDE_LOG
    from cosmosforge.core.rollouts.trace import clean_attempt

    agent = tmp_path / "cosmosforge-rollout/trial/agent"
    agent.mkdir(parents=True)
    checkpoint = agent / PARTIAL_CLAUDE_LOG
    checkpoint.write_text('{"type":"assistant"}\n')
    native_session = agent / "sessions"
    native_session.mkdir()
    (native_session / "session.jsonl").touch()

    clean_attempt(tmp_path)
    clean_attempt(tmp_path)

    assert list(agent.iterdir()) == [checkpoint]


def test_cleanup_discards_an_oversized_checkpoint(tmp_path):
    from cosmosforge.core.agent_usage import PARTIAL_CLAUDE_LOG, PARTIAL_CLAUDE_LOG_MAX_BYTES
    from cosmosforge.core.rollouts.trace import retain_trajectory

    trial = tmp_path / "trial"
    agent = trial / "agent"
    agent.mkdir(parents=True)
    checkpoint = agent / PARTIAL_CLAUDE_LOG
    with checkpoint.open("wb") as stream:
        stream.truncate(PARTIAL_CLAUDE_LOG_MAX_BYTES + 1)

    assert retain_trajectory(trial) == {"trace": None}
    assert not checkpoint.exists()


def test_rollout_preserves_task_declared_agent_timeout(tmp_path, monkeypatch):
    task = tmp_path / "task"
    task.mkdir()
    (task / "task.toml").write_text('schema_version = "1.4"\n'
                                     '[agent]\ntimeout_sec = 28800\n')
    config = tmp_path / "ds.toml"
    config.write_text('model = "deepseek-flash"\n')
    monkeypatch.setenv("COSMOSFORGE_CODEX_CONFIG", str(config))

    def fake_run(command, **kwargs):
        data = yaml.safe_load((tmp_path / "jobs/job-config.yaml").read_text())
        assert "override_timeout_sec" not in data["agents"][0]
        assert kwargs["timeout"] > 2 * 28800
        return SimpleNamespace(returncode=1, stderr="failed")

    monkeypatch.setattr(subprocess, "run", fake_run)
    rollout.run_rollout("task", task, tmp_path / "jobs", 2, harness="codex")


def test_other_harbor_harness_uses_selected_model_without_codex_config(tmp_path, monkeypatch):
    monkeypatch.setenv("METTO_KIMI_API_KEY", "test-key")
    settings = rollout_settings(tmp_path, harness="claude-code", model="kimi-k3.1-pro",
                                proxy_url="http://172.17.0.1:43001")
    assert settings["harness"] == "claude-code"
    assert settings["model"] == "kimi-k3.1-pro"
    assert settings["kwargs"] == {"reasoning_effort": "max"}


def test_codex_binary_overlay_supplies_ca_bundle(tmp_path, monkeypatch):
    binary = tmp_path / "vendor" / "bin" / "codex"
    binary.parent.mkdir(parents=True)
    binary.write_text("binary")
    binary.chmod(0o755)
    ripgrep = tmp_path / "vendor" / "codex-path" / "rg"
    ripgrep.parent.mkdir()
    ripgrep.write_text("binary")
    ripgrep.chmod(0o755)
    bundle = tmp_path / "ca.crt"
    bundle.write_text("certificates")
    monkeypatch.setenv("COSMOSFORGE_CODEX_BINARY", str(binary))
    monkeypatch.setenv("COSMOSFORGE_CA_BUNDLE", str(bundle))
    overlays = docker_overlays(tmp_path / "job")
    config = yaml.safe_load(Path(overlays[-1]).read_text())["services"]["main"]
    assert config["environment"]["SSL_CERT_FILE"] == "/etc/ssl/certs/ca-certificates.crt"
    assert {volume["source"] for volume in config["volumes"]} == {
        str(binary), str(bundle), str(ripgrep)}
