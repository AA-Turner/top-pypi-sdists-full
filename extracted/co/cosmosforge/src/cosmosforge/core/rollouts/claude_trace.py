"""Recover Harbor ATIF from the Claude Code stdout stream without model calls."""

import json
import logging
from pathlib import Path
from tempfile import TemporaryDirectory

from cosmosforge.core.agent_usage import _claude_usage


def convert(stream: Path, instruction: str) -> dict:
    from harbor.agents.installed.claude_code import ClaudeCode
    from harbor.models.trajectories.trajectory import Trajectory

    class OfflineClaude(ClaudeCode):
        # Only the transcript adapter is needed. Never initialize a live agent.
        def __init__(self):
            self.logger = logging.getLogger(__name__)
            self.model_name = None

        def _estimate_step_costs(self, steps):
            return None

    init, result = {}, {}
    calls, outputs = [], []
    broken = False
    with TemporaryDirectory(prefix="cf-atif-") as tmp:
        directory = Path(tmp)
        with stream.open("rb") as source, (directory / "session.jsonl").open("w") as dest:
            if instruction:
                print(json.dumps({"type": "user", "message": {"role": "user", "content": instruction}}), file=dest)
            for raw in source:
                if not raw.strip() or raw.startswith(b"[claude-code:"):
                    continue
                try:
                    event = json.loads(raw)
                except ValueError:
                    broken = True
                    continue
                kind = event.get("type")
                if init and event.get("session_id", init.get("session_id")) != init.get("session_id"):
                    raise ValueError("Mixed Claude sessions")
                if kind == "system" and event.get("subtype") == "init":
                    if init:
                        raise ValueError("Repeated Claude session")
                    init = event
                elif kind == "result":
                    result = event
                elif kind in ("assistant", "user"):
                    if result:
                        broken = True
                    content = event["message"]["content"]
                    if isinstance(content, list):
                        for block in content:
                            if block["type"] == "tool_use":
                                calls.append(block["id"])
                            if block["type"] == "tool_result":
                                outputs.append(block["tool_use_id"])
                    print(json.dumps(event, ensure_ascii=False), file=dest)
        session = init.get("session_id") or result.get("session_id")
        if not session:
            raise ValueError("Missing Claude session ID")
        agent = OfflineClaude()
        agent.model_name = init.get("model")
        trajectory = agent._convert_events_to_trajectory(directory, logs_dir=directory)
        if not trajectory or not any(s.source == "agent" for s in trajectory.steps):
            raise ValueError("Empty Claude transcript")
        data = trajectory.to_json_dict()
    data["session_id"] = session
    data["agent"]["version"] = init.get("claude_code_version") or "unknown"
    steps = data["steps"]
    if instruction and steps[0]["message"] != instruction:
        raise ValueError("Instruction mismatch")
    actual = [c["tool_call_id"] for s in steps for c in s.get("tool_calls", [])]
    observed = [r["source_call_id"] for s in steps for r in s.get("observation", {}).get("results", [])
                if r.get("source_call_id")]
    if sorted(actual) != sorted(calls) or sorted(observed) != sorted(outputs):
        raise ValueError("Incomplete tool conversion")
    complete = bool(instruction and not broken and result.get("subtype") == "success"
                    and result.get("is_error") is False and result.get("session_id") == session
                    and sorted(calls) == sorted(outputs) and steps[-1]["source"] == "agent"
                    and not steps[-1].get("tool_calls") and isinstance(result.get("result"), str)
                    and steps[-1]["message"].strip() == result["result"].strip())
    metrics = data["final_metrics"]
    metrics["extra"] = {**(metrics.get("extra") or {}), "recovered_from": "claude_stream",
                        "partial": not complete}
    usage = _claude_usage(stream)
    for k, field in (("cost_usd", "cost_usd"), ("input_tokens", "prompt_tokens"),
                     ("output_tokens", "completion_tokens"), ("cached_input_tokens", "cached_tokens")):
        if k in usage:
            metrics["total_" + field] = usage[k]
    Trajectory.model_validate(data)
    return data
