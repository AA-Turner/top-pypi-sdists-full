import asyncio
import json
from types import SimpleNamespace

import pytest
from harbor.models.trial.result import TrialResult

from cosmosforge.core.agent_usage import BRIDGE_USAGE, agent_usage
from cosmosforge.core.k8s.model import collect_usage
from cosmosforge.core.k8s.scheduling import agent_exec
from cosmosforge.core.rollout import rollout_result


def test_oom_retains_the_checkpoint_with_partial_usage(tmp_path, monkeypatch):
    trial = tmp_path / "trial"
    trial.mkdir()
    (trial / "result.json").write_text("{}")
    message = {"id": "message-1", "usage": {"input_tokens": 10, "output_tokens": 4,
                                          "cache_read_input_tokens": 6, "cache_creation_input_tokens": 2}}
    event = json.dumps({"type": "assistant", "message": message}).encode() + b"\n"
    chunks = iter((event, event + b'{"type":'))
    offsets = []

    async def call(args, **kwargs):
        command = args[-1]
        if "tail -c +" in command:
            offsets.append(int(command.split("tail -c +")[1].split()[0]))
            try:
                return 0, b"\n" + next(chunks), b""
            except StopIteration:
                raise RuntimeError("task OOMKilled") from None
        return 0, b"", b""

    async def upload(source, target):
        assert source.is_file()

    async def sleep(delay):
        pass

    monkeypatch.setattr(agent_exec.asyncio, "sleep", sleep)
    env = SimpleNamespace(pod="trial", _call=call, _guard=lambda args: args,
                          trial_paths=SimpleNamespace(trial_dir=trial), upload_file=upload)
    with pytest.raises(RuntimeError, match="OOMKilled"):
        asyncio.run(agent_exec.run(env, b"claude --verbose --output-format=stream-json --print"))
    assert offsets == [1, len(event) + 1, 2 * len(event) + len(b'{"type":') + 1]

    monkeypatch.setattr(TrialResult, "model_validate_json", lambda _: SimpleNamespace(
        exception_info=SimpleNamespace(exception_type="RuntimeError", exception_message="OOMKilled"),
        verifier_result=None, agent_result=None))
    report = rollout_result("task", tmp_path, 1, {"harness": "claude-code", "model": "qwen4-35b"},
                            SimpleNamespace(returncode=1, stderr=""))["trials"][0]
    assert report["reward"] is None
    assert report["trace"] is None
    checkpoint = trial / "agent" / agent_exec.PARTIAL_CLAUDE_LOG
    assert report["partial_trace"] == str(checkpoint)
    assert checkpoint.read_bytes() == event + event + b'{"type":'
    assert report["agent_usage"] == {"input_tokens": 18, "output_tokens": 4,
                                     "cached_input_tokens": 6, "steps": 1, "partial": True}


def test_large_download_does_not_replace_the_bounded_checkpoint(tmp_path):
    checkpoint = tmp_path / agent_exec.PARTIAL_CLAUDE_LOG
    checkpoint.write_bytes(b"first line\n")
    raw_log = tmp_path / "claude-code.txt"
    with raw_log.open("wb") as stream:
        stream.write(checkpoint.read_bytes())
        stream.truncate(agent_exec.TRACE_LIMIT_BYTES + 1)

    agent_exec.share_claude_log(tmp_path)

    assert not checkpoint.samefile(raw_log)
    assert checkpoint.read_bytes() == b"first line\n"
    assert raw_log.stat().st_size == agent_exec.TRACE_LIMIT_BYTES + 1


def test_checkpoint_poll_caps_the_last_chunk(tmp_path, monkeypatch):
    monkeypatch.setattr(agent_exec, "TRACE_LIMIT_BYTES", 10)
    monkeypatch.setattr(agent_exec, "TRACE_CHUNK_BYTES", 8)
    source = b"abcdefghijklmnop"
    requests = []

    async def call(args, **kwargs):
        command = args[-1]
        if "head -c" in command:
            length = int(command.rsplit("head -c ", 1)[1])
            offset = int(command.split("tail -c +")[1].split()[0]) - 1
            requests.append((offset, length))
            return 0, b"\n" + source[offset:offset + length], b""
        if command.startswith("if test -f"):
            raise RuntimeError("agent stopped")
        return 0, b"", b""

    async def upload(*args):
        pass

    async def sleep(*args):
        pass

    monkeypatch.setattr(agent_exec.asyncio, "sleep", sleep)
    env = SimpleNamespace(pod="trial", _call=call, _guard=lambda args: args,
                          trial_paths=SimpleNamespace(trial_dir=tmp_path), upload_file=upload)
    with pytest.raises(RuntimeError, match="agent stopped"):
        asyncio.run(agent_exec.run(env, b"claude --verbose --output-format=stream-json --print"))
    assert requests == [(0, 8), (8, 2)]
    assert (tmp_path / "agent" / agent_exec.PARTIAL_CLAUDE_LOG).read_bytes() == source[:10]


def test_bridge_usage_recovers_oom_token_counts(tmp_path):
    result = tmp_path / "result.json"
    agent = tmp_path / "agent"
    agent.mkdir()
    (agent / agent_exec.PARTIAL_CLAUDE_LOG).write_text(json.dumps({
        "type": "assistant", "message": {"id": "msg", "usage": {"input_tokens": 0, "output_tokens": 0}}
    }))
    assert agent_usage(result) == {"steps": 1, "partial": True}
    counts = {"input_tokens": 120, "output_tokens": 45, "cached_input_tokens": 30}

    async def call(args, **kwargs):
        assert args[2:4] == ["-c", "model-bridge"]
        return 0, json.dumps(counts).encode(), b""

    environment = SimpleNamespace(model_bridge={"model": "qwen4-35b", "harness": "claude-code"},
                                  trial_paths=SimpleNamespace(trial_dir=tmp_path), pod="trial", _call=call)
    asyncio.run(collect_usage(environment))
    assert json.loads((tmp_path / BRIDGE_USAGE).read_text()) == counts
    assert agent_usage(result) == {**counts, "steps": 1, "partial": True}


def test_thinking_token_checkpoints_are_compacted_on_agent_failure(tmp_path, monkeypatch):
    import json

    trial = tmp_path / "trial"
    trial.mkdir()
    (trial / "result.json").write_text("{}")
    events = b"".join(json.dumps({
        "type": "system", "subtype": "thinking_tokens", "estimated_tokens": i,
        "estimated_tokens_delta": 1, "session_id": "s", "uuid": f"event-{i}",
    }, separators=(",", ":")).encode() + bytes([10]) for i in range(1, 101))
    chunks = iter((events[:701], events[701:]))

    async def call(args, **kwargs):
        command = args[-1]
        if "tail -c +" in command:
            try:
                return 0, bytes([10]) + next(chunks), b""
            except StopIteration:
                raise RuntimeError("task OOMKilled") from None
        return 0, b"", b""

    async def upload(*args):
        pass

    async def sleep(*args):
        pass

    monkeypatch.setattr(agent_exec.asyncio, "sleep", sleep)
    env = SimpleNamespace(pod="trial", _call=call, _guard=lambda args: args,
                          trial_paths=SimpleNamespace(trial_dir=trial), upload_file=upload)
    with pytest.raises(RuntimeError, match="OOMKilled"):
        asyncio.run(agent_exec.run(env, b"claude --verbose --output-format=stream-json --print"))
    checkpoint = trial / "agent" / agent_exec.PARTIAL_CLAUDE_LOG
    rows = [json.loads(line) for line in checkpoint.read_bytes().splitlines()]
    assert len(rows) == 1
    assert rows[0]["estimated_tokens"] == 100
    assert rows[0]["estimated_tokens_delta"] == 100
    assert rows[0]["aggregated_count"] == 100


def test_oracle_checkpoint_keeps_raw_bytes(tmp_path, monkeypatch):
    responses = iter([b"\nraw oracle log\n"])

    async def call(args, **kwargs):
        if "tail -c +" in args[-1]:
            if chunk := next(responses, None):
                return 0, chunk, b""
            raise RuntimeError("stopped")
        return 0, b"", b""

    async def noop(*args):
        pass

    monkeypatch.setattr(agent_exec.asyncio, "sleep", noop)
    env = SimpleNamespace(pod="trial", _call=call, _guard=lambda args: args,
                          trial_paths=SimpleNamespace(trial_dir=tmp_path), upload_file=noop)
    with pytest.raises(RuntimeError, match="stopped"):
        asyncio.run(agent_exec.run(env, b"(/solution/solve.sh) > /logs/agent/oracle.txt 2>&1"))
    assert (tmp_path / "agent/oracle.partial.txt").read_bytes() == b"raw oracle log\n"
