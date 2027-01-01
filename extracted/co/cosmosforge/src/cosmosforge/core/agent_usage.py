"""Compact usage summaries from agent logs and Harbor trial artifacts."""

import json
import math
from pathlib import Path

USAGE_VERSION = 3
PARTIAL_CLAUDE_LOG = "claude-code.partial.jsonl"
PARTIAL_CLAUDE_LOG_MAX_BYTES = 64 * 1024 ** 2
BRIDGE_USAGE = "qwen-bridge-usage.json"


def _read_object(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def _count(value) -> bool:
    return type(value) is int and value >= 0


def _cost(value) -> bool:
    return _count(value) or (type(value) is float and value >= 0 and math.isfinite(value))


def _claude_usage(path: Path) -> dict:
    try:
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                try:
                    event = json.loads(line)
                except (ValueError, RecursionError):
                    continue
                if not isinstance(event, dict) or event.get("type") != "result":
                    continue
                usage = event.get("usage")
                cost = event.get("total_cost_usd")
                if not isinstance(usage, dict) or not _cost(cost):
                    continue
                uncached, output, read, written = (usage.get(key) for key in (
                    "input_tokens", "output_tokens", "cache_read_input_tokens",
                    "cache_creation_input_tokens"))
                if all(_count(value) for value in (uncached, output, read, written)):
                    return {"input_tokens": uncached + read + written, "output_tokens": output,
                            "cached_input_tokens": read, "cost_usd": cost}
    except (OSError, UnicodeError):
        pass
    return {}


def agent_usage(result: Path, context: dict | None = None, *, root: Path | None = None) -> dict:
    trace = result.parent / "agent" / "trajectory.json"
    claude_log = trace.with_name("claude-code.txt")
    checkpoint = trace.with_name(PARTIAL_CLAUDE_LOG)
    bridge = result.with_name(BRIDGE_USAGE)
    if root is not None:
        try:
            if not all(path.resolve().is_relative_to(root) for path in (result, trace, claude_log, checkpoint, bridge)):
                return {}
        except (OSError, RuntimeError, ValueError):
            return {}
    final_usage = _claude_usage(claude_log)
    usage = final_usage
    trajectory = _read_object(trace)
    if not usage:
        if context is None:
            context = _read_object(result).get("agent_result")
        usage = _harbor_usage(context, trajectory)
    steps = trajectory.get("steps")
    if isinstance(steps, list) and all(
        isinstance(step, dict) and step.get("source") in ("agent", "user", "system")
        for step in steps
    ):
        usage["steps"] = sum(step["source"] == "agent" and not step.get("is_copied_context")
                             for step in steps)
    metrics = trajectory.get("final_metrics")
    extra = metrics.get("extra") if isinstance(metrics, dict) else None
    if isinstance(extra, dict) and extra.get("partial") and extra.get("recovered_from") == "claude_stream":
        usage["partial"] = True
    if not trajectory and checkpoint.is_file():
        final = final_usage or _claude_usage(checkpoint)
        partial = _claude_partial_usage(checkpoint)
        usage = {**partial, **usage, **final}
        if partial and not final:
            usage["partial"] = True
            if not any(partial.get(key) for key in ("input_tokens", "output_tokens", "cached_input_tokens")):
                for key in ("input_tokens", "output_tokens", "cached_input_tokens"):
                    if usage.get(key) == 0:
                        usage.pop(key)
    provider_usage = _read_object(bridge)
    if all(_count(provider_usage.get(key)) for key in ("input_tokens", "output_tokens", "cached_input_tokens")):
        usage.update({key: provider_usage[key] for key in ("input_tokens", "output_tokens", "cached_input_tokens")})
    return usage


def _claude_partial_usage(path: Path) -> dict:
    # Claude can emit separate content blocks for the same API response.
    # Count its message and usage once even when multiple blocks are logged.
    messages = {}
    try:
        with path.open(encoding="utf-8", errors="replace") as stream:
            for line in stream:
                try:
                    event = json.loads(line)
                except (ValueError, RecursionError):
                    continue
                if not isinstance(event, dict) or event.get("type") != "assistant":
                    continue
                message = event.get("message")
                if not isinstance(message, dict):
                    continue
                identifier = message.get("id") or event.get("uuid")
                if isinstance(identifier, str) and identifier:
                    counts = message.get("usage")
                    recorded = messages.setdefault(identifier, {})
                    if isinstance(counts, dict):
                        for key, value in counts.items():
                            if _count(value):
                                recorded[key] = max(recorded.get(key, 0), value)
    except OSError:
        return {}
    if not messages:
        return {}
    usage = {"steps": len(messages)}
    totals = {}
    for counts in messages.values():
        for key, value in counts.items():
            totals[key] = totals.get(key, 0) + value
    if "input_tokens" in totals:
        usage["input_tokens"] = sum(totals.get(key, 0) for key in (
            "input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    for key, source in (("output_tokens", "output_tokens"),
                        ("cached_input_tokens", "cache_read_input_tokens")):
        if source in totals:
            usage[key] = totals[source]
    return usage


def _harbor_usage(context, trajectory: dict) -> dict:
    context = context if isinstance(context, dict) else {}
    metrics = trajectory.get("final_metrics")
    metrics = metrics if isinstance(metrics, dict) else {}
    agent = trajectory.get("agent")
    claude = isinstance(agent, dict) and agent.get("name") == "claude-code"
    usage = {}
    for key, agent_key, trace_key, valid in (
        ("input_tokens", "n_input_tokens", "total_prompt_tokens", _count),
        ("output_tokens", "n_output_tokens", "total_completion_tokens", _count),
        ("cached_input_tokens", "n_cache_tokens", "total_cached_tokens", _count),
        ("cost_usd", "cost_usd", "total_cost_usd", _cost),
    ):
        reported, recorded = context.get(agent_key), metrics.get(trace_key)
        # Harbor's Claude adapter writes zero when a trajectory token total is missing.
        if claude and metrics and key != "cost_usd" and reported == 0:
            reported = recorded
        for value in (reported, recorded):
            if valid(value):
                usage[key] = value
                break
    return usage


def usage_fields(result: Path, context: dict | None = None, *, root: Path | None = None) -> dict:
    return {"agent_usage": agent_usage(result, context, root=root),
            "agent_usage_version": USAGE_VERSION}


def rubric_trials(job_dir: Path, *, root: Path | None = None) -> list[dict]:
    if root is not None:
        try:
            if not job_dir.resolve().is_relative_to(root):
                return []
        except (OSError, RuntimeError, ValueError):
            return []
    return [{"index": index, **usage_fields(result, root=root)}
            for index, result in enumerate(sorted(job_dir.glob("*/result.json")), 1)]
