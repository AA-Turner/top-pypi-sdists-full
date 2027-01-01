"""Cleanup and recovery of Claude Code Harbor event streams."""

import json

import pytest
from harbor.models.trajectories.trajectory import Trajectory

from cosmosforge.core.agent_usage import agent_usage, PARTIAL_CLAUDE_LOG
from cosmosforge.core.rollouts.trace import retain_trajectory


def stream(path, complete=True):
    events = [
        {"type": "system", "subtype": "init", "session_id": "abc", "claude_code_version": "1.2.3"},
        {"type": "assistant", "message": {"id": "a", "role": "assistant", "model": "flash",
          "content": [{"type": "tool_use", "name": "Read", "id": "call", "input": {"file": "x"}}]}},
        {"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "call", "content": "ok"}]}},
        {"type": "assistant", "message": {"id": "b", "role": "assistant", "model": "flash",
          "content": [{"type": "text", "text": "finished"}]}},
        {"type": "result", "session_id": "abc", "subtype": "success", "is_error": False,
         "result": "finished", "total_cost_usd": 1.5, "usage": {"input_tokens": 10,
         "output_tokens": 20, "cache_read_input_tokens": 3, "cache_creation_input_tokens": 0}},
    ]
    text = "\n".join(json.dumps(e) for e in events if complete or e["type"] != "result")
    path.write_text(text if complete else text + '\n{"type":')


@pytest.mark.parametrize("filename", [PARTIAL_CLAUDE_LOG, "claude-code.txt"])
@pytest.mark.parametrize("complete", [True, False])
def test_recovery_retains_only_atif(tmp_path, filename, complete):
    agent = tmp_path / "agent"
    agent.mkdir()
    (tmp_path / "instruction.md").write_text("Solve this.\n")
    stream(agent / filename, complete)
    trace = agent / "trajectory.json"
    trace.write_text("{}" if complete else '{"bad": }')
    fields = retain_trajectory(tmp_path, task_dir=tmp_path)
    assert list(agent.iterdir()) == [trace]
    assert fields == retain_trajectory(tmp_path)
    assert fields["trace" if complete else "partial_trace"] == str(trace)
    data = Trajectory.model_validate_json(trace.read_bytes())
    assert data.session_id == "abc" and data.steps[0].message == "Solve this.\n"
    assert data.steps[1].observation.results[0].source_call_id == "call"
    assert data.steps[-1].message == "finished"
    assert data.final_metrics.extra["partial"] is not complete
    usage = agent_usage(tmp_path / "result.json")
    if complete:
        assert usage["input_tokens"] == 13 and usage["cost_usd"] == 1.5
    else:
        assert fields["trace"] is None and usage["partial"]


def test_recovery_prefers_complete_stdout_over_truncated_checkpoint(tmp_path):
    agent = tmp_path / "agent"
    agent.mkdir()
    (tmp_path / "instruction.md").write_text("Task")
    stream(agent / PARTIAL_CLAUDE_LOG, False)
    stream(agent / "claude-code.txt")
    assert retain_trajectory(tmp_path, task_dir=tmp_path)["trace"]
    assert list(agent.iterdir()) == [agent / "trajectory.json"]


def test_agent_timeout_after_success_keeps_reward_and_usable_trace(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from harbor.models.trial.result import TrialResult
    from cosmosforge.core.rollouts.harbor_runner import AGENT_FAILURE
    from cosmosforge.core.rollouts.retry import recover

    trial = tmp_path / "job/trial"
    (trial / "agent").mkdir(parents=True)
    (tmp_path / "instruction.md").write_text("Solve")
    (trial / "result.json").write_text("{}")
    (trial / AGENT_FAILURE).write_text(json.dumps({"type": "AgentTimeoutError", "message": "late"}))
    stream(trial / "agent" / PARTIAL_CLAUDE_LOG)
    monkeypatch.setattr(TrialResult, "model_validate_json", lambda _:
        SimpleNamespace(verifier_result=SimpleNamespace(rewards={"reward": 1}),
                        agent_result=None, exception_info=None))
    result = recover("t", tmp_path, 1, {"harness": "claude-code", "model": "flash"},
                     {"job_name": "job", "tasks": [{"path": str(tmp_path)}]},
                     SimpleNamespace(returncode=0, stderr=""), 60)
    t = result["trials"][0]
    assert t["reward"] == 1 and t["agent_error"] == "AgentTimeoutError"
    assert t["trace"] == t["attempts"][0]["trace"] == str(trial / "agent/trajectory.json")
    assert result["partial_retries_used"] == 0
