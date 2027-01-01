"""Bound reads of Harbor ATIF and in-progress harness checkpoints."""

import json
import os
from stat import S_ISREG

from ..artifacts import read_json

TRACE_LIMIT = 64 * 1024 * 1024
TEXT_LIMIT = 12_000
STEP_COUNT = 20


def tail(path, scope, limit):
    try:
        path = path.resolve(strict=True)
        if not path.is_relative_to(scope) or not S_ISREG(path.stat().st_mode):
            return ""
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK), "rb") as stream:
            info = os.fstat(stream.fileno())
            if not S_ISREG(info.st_mode):
                return ""
            start = max(0, info.st_size - limit)
            stream.seek(start)
            body = stream.read(limit).decode("utf-8", "replace")
            return body.partition("\n")[2] if start else body
    except (OSError, RuntimeError):
        return ""


def excerpt(value):
    if value is None:
        return None
    if not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False, indent=2)
    return value[:TEXT_LIMIT] + ("\n[Excerpt truncated]" if len(value) > TEXT_LIMIT else "")


def evidence(scope, directory):
    result = read_json(directory / "result.json", scope, max_bytes=2 * 1024 * 1024)
    exc = result.get("exception_info") or {}
    return {
        "error": excerpt(exc.get("exception_message")),
        "exception": excerpt(exc.get("exception_type")),
        "traceback": excerpt(exc.get("exception_traceback") or
                             tail(directory / "exception.txt", scope, TEXT_LIMIT)),
        "log": excerpt(tail(directory / "trial.log", scope, TEXT_LIMIT)),
        "verifier_stderr": excerpt(tail(directory / "verifier/test-stderr.txt", scope, TEXT_LIMIT)),
    }


def step_fields(step):
    calls = step.get("tool_calls") or []
    observations = (step.get("observation") or {}).get("results") or []
    return {
        "id": step.get("step_id"), "source": step.get("source"), "timestamp": step.get("timestamp"),
        "model": step.get("model_name"), "message": excerpt(step.get("message")),
        "reasoning": excerpt(step.get("reasoning_content")),
        "calls": [{"name": excerpt(call.get("function_name")), "arguments": excerpt(call.get("arguments")),
                   "output": excerpt([result.get("content") for result in observations
                                      if result.get("source_call_id") == call.get("tool_call_id")])}
                  for call in calls[:8]],
        "calls_omitted": max(0, len(calls) - 8),
        "observations": excerpt([result.get("content") for result in observations
                                 if not result.get("source_call_id")] or None),
        "metrics": excerpt(step.get("metrics")),
    }


def page(scope, directory, offset):
    agent = directory / "agent"
    path = agent / "trajectory.json"
    trajectory = read_json(path, scope, max_bytes=TRACE_LIMIT)
    steps = trajectory.get("steps")
    if isinstance(steps, list) and steps:
        extra = (trajectory.get("final_metrics") or {}).get("extra") or {}
        return {"format": trajectory.get("schema_version") or "Harbor ATIF",
                **({"partial": True} if extra.get("partial") else {}),
                "steps": [step_fields(step) for step in steps[offset:offset + STEP_COUNT]
                          if isinstance(step, dict)],
                "total": len(steps),
                "next": offset + STEP_COUNT if len(steps) > offset + STEP_COUNT else None}
    for name in ("claude-code.partial.jsonl", "codex.txt", "claude-code.txt", "pi.txt", "oracle.txt"):
        body = tail(agent / name, scope, 256 * 1024)
        if not body:
            continue
        if name != "oracle.txt":
            events = []
            for line in body.splitlines():
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if isinstance(event, dict):
                    events.append(event)
            if events:
                steps = [{"id": offset + index, "source": event.get("type") or "Event",
                          "message": excerpt(event)} for index, event in
                         enumerate(events[offset:offset + STEP_COUNT], 1)]
                return {"format": name, "partial": True, "steps": steps, "total": len(events),
                        "next": offset + STEP_COUNT if len(events) > offset + STEP_COUNT else None}
        return {"format": name, "partial": True, "log": excerpt(body[-TEXT_LIMIT:])}
    return None
