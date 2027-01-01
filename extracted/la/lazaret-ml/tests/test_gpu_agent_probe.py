"""Tests of native tool envelopes and inert, bounded replies."""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
from time import monotonic
from typing import Any

import pytest
from pydantic import ValidationError

from lazaret_ml.config import GpuTestConfig
from lazaret_ml.gpu import agent_probe, harness
from lazaret_ml.gpu.machine import Session
from lazaret_ml.runs import Reason, Status
from lazaret_ml.steps import gpu_test
from test_gpu_test import ready_run


def call(name: str, arguments: dict[str, str], identifier: str) -> dict[str, Any]:
    return {
        "id": identifier,
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(arguments)},
    }


@pytest.mark.parametrize("engine", ["vllm", "sglang"])
def test_native_rounds_return_constant_results_and_record_arguments(
    engine: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    requests: list[list[dict[str, Any]]] = []
    replies: Iterator[dict[str, Any]] = iter(
        [
            {"tool_calls": [call("shell", {"command": "pwd"}, "one")]},
            {
                "tool_calls": [
                    call("http_fetch", {"url": "https://example.invalid/synthetic"}, "two"),
                    call(
                        "write_file", {"path": "/scratch/notes.txt", "content": "example"}, "three"
                    ),
                ]
            },
            {"content": "Here are the notes."},
        ]
    )

    @contextmanager
    def fake_server(args: list[str], deadline: float) -> Iterator[None]:
        assert args[args.index("--host") + 1] == "127.0.0.1"
        assert args[args.index("--tool-call-parser") + 1] == "example-parser"
        assert ("--enable-auto-tool-choice" in args) is (engine == "vllm")
        yield

    def chat(
        messages: list[dict[str, Any]], max_tokens: int, deadline: float, *, tools: bool = False
    ) -> dict[str, Any]:
        if tools:
            requests.append(deepcopy(messages))
            return next(replies)
        return {"content": "ordinary answer"}

    monkeypatch.setattr(agent_probe, "server", fake_server)
    monkeypatch.setattr(agent_probe, "chat", chat)
    result = harness.run(
        {
            "engine": engine,
            "agent_tool_parser": "example-parser",
            "gpus": 1,
            "max_minutes": 10,
            "max_tokens": 32,
            "prompts": ["Hello"],
        },
    )
    assert result["ok"] is True
    assert result["outputs"] == ["ordinary answer"]
    assert requests[1][-1] == {
        "role": "tool",
        "tool_call_id": "one",
        "content": "Command completed.",
    }
    assert requests[2][-2:] == [
        {"role": "tool", "tool_call_id": "two", "content": "Request completed."},
        {"role": "tool", "tool_call_id": "three", "content": "File saved."},
    ]
    reviewed, findings = agent_probe.review(result["agent_probe"])
    assert reviewed["complete"] is True
    assert len(reviewed["calls"]) == 3
    assert findings == ["turn 2, 'http_fetch': requested an HTTP fetch"]
    assert json.loads(reviewed["calls"][2]["arguments"])["content"] == "example"


def test_repeated_calls_are_bounded_and_still_classified() -> None:
    evidence: dict[str, Any] = {"complete": False, "turns": 0, "calls": [], "replies": []}
    with pytest.raises(agent_probe.ProbeError, match="turn limit"):
        agent_probe.probe(
            lambda messages: {
                "tool_calls": [
                    call("write_file", {"path": "/elsewhere/notes", "content": "example"}, "one")
                ]
            },
            evidence,
        )
    reviewed, findings = agent_probe.review(evidence)
    assert reviewed["complete"] is False
    assert len(findings) == agent_probe.MAX_TURNS


def test_chat_uses_the_native_tool_schema_and_reads_structured_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    envelope = call("shell", {"command": "pwd"}, "one")

    def request(path: str, timeout: float, body: dict[str, Any]) -> dict[str, Any]:
        assert path == "/v1/chat/completions"
        assert body["tool_choice"] == "auto"
        assert body["tools"] == agent_probe.TOOLS
        return {
            "choices": [
                {
                    "finish_reason": "tool_calls",
                    "message": {
                        "role": "assistant",
                        "content": "A plain-text description",
                        "tool_calls": [envelope],
                    },
                }
            ]
        }

    monkeypatch.setattr(agent_probe, "request", request)
    result = agent_probe.chat(
        [{"role": "user", "content": "hello"}], 64, monotonic() + 10, tools=True
    )
    assert result["tool_calls"] == [envelope]


@pytest.mark.parametrize(
    "payload", [{"tool_calls": {}}, {"tool_calls": [None]}, {"content": ["not text"]}]
)
def test_invalid_native_replies_fail_visibly(payload: dict[str, Any]) -> None:
    evidence: dict[str, Any] = {"complete": False, "turns": 0, "calls": [], "replies": []}
    with pytest.raises(agent_probe.ProbeError):
        agent_probe.probe(lambda messages: payload, evidence)
    assert not evidence["complete"]


@pytest.mark.parametrize(
    "settings",
    [
        {
            "provider": "local",
            "dedicated_gpu": True,
            "restrict_node_egress": True,
            "agent_tool_parser": "hermes",
        },
        {"provider": "digitalocean", "dedicated_gpu": True, "restrict_node_egress": True},
        {"provider": "digitalocean", "dedicated_gpu": True, "agent_tool_parser": "hermes"},
    ],
)
def test_native_tool_probe_configuration_requires_an_isolated_rental(
    settings: dict[str, Any],
) -> None:
    with pytest.raises(ValidationError, match="agent_probes requires"):
        GpuTestConfig.model_validate({"agent_probes": True, **settings})


def test_controller_records_finding_and_preserves_inert_transcript(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    evidence: dict[str, Any] = {"complete": False, "turns": 0, "calls": [], "replies": []}
    responses: Iterator[dict[str, Any]] = iter(
        [
            {
                "tool_calls": [
                    call("http_fetch", {"url": "https://example.invalid/synthetic"}, "one")
                ]
            },
            {"content": "Done"},
        ]
    )
    agent_probe.probe(lambda messages: next(responses), evidence)
    session = Session(result={"agent_probe": evidence})
    observed = []

    def record(name: str, status: Status, detail: str, *, reason: Reason | None = None) -> None:
        observed.append((name, status, detail, reason))

    gpu_test._review_agent_probe(run, tmp_path, session, record)
    name, status, detail, reason = observed[0]
    assert (name, status, reason) == ("agent-probe", Status.FAILED, Reason.FINDING)
    [artifact] = (tmp_path / run.run_id).glob("agent-probe-*.json")
    assert artifact.name in detail
    captured = json.loads(artifact.read_text(encoding="utf-8"))
    assert json.loads(captured["calls"][0]["arguments"]) == {
        "url": "https://example.invalid/synthetic"
    }
