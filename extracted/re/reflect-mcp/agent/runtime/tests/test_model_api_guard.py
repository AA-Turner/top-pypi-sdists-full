# @scry.entry
# id: code.test-model-api-guard~f470aa26
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:testing"
#   - "testing"
#   - "topic:llm"
#   - "llm"
#   - "topic:test-isolation"
#   - "test-isolation"
#   - "scope:reflect-worker"
#   - "reflect-worker"
# summary: >
#   Tests for the model API guard in the root conftest.py: an unstubbed
#   call to agent.lib.llm.complete inside the suite is refused before a
#   socket opens and the refused request is recorded; a test marked
#   @pytest.mark.model_api passes the guard; the guard names Anthropic,
#   OpenRouter, OpenAI and Bedrock hosts and the /v1/messages path on any
#   host (the localhost:9000 OAuth proxy). Also: model_api marker,
#   ModelAPICallBlocked, blocked_model_calls, test suite made a live
#   planner call, unstubbed llm.complete, no model calls from tests,
#   patch.dict sys.modules drops agent.lib.llm.
# rationale: >
#   Architect request 83302a17 (2026-12-17): in one test order the 429
#   planner test's stub was missed and the dispatcher's planning pass
#   sent a real request to the localhost:9000 proxy. These tests show
#   the guard that stops any such request from leaving the machine.
# applies: >
#   writing a test that calls agent.lib.llm, adding a model provider to
#   agent.lib.llm, reading a test failure about a refused model API
#   request, writing a test that means to call a real model
# seeded_questions:
#   - "How do tests stop a real model call?"
#   - "Why did a test fail with: tried to call a model API?"
#   - "How does a test opt in to calling the model?"
#   - "model_api marker pytest"
#   - "unstubbed llm.complete test guard"
# @scry.entry.end
"""The root conftest refuses model API requests from tests.

The guard sits in httpx's transports, so it holds even when an earlier
test's patch.dict("sys.modules", ...) has made agent.lib.llm a fresh
module that no monkeypatch reached (architect request 83302a17).
"""
from __future__ import annotations

import importlib
import socket
import sys
from pathlib import Path

import httpx
import pytest

# A base URL that takes the /v1/messages path, on a loopback port where
# nothing listens: if the guard ever failed, the request would be
# refused by the kernel, not answered by a model.
_DEAD_BASE_URL = "http://127.0.0.1:9"


@pytest.fixture()
def connects(monkeypatch):
    """Record every socket connect made during the test."""
    seen: list = []
    real = socket.socket.connect

    def record(self, address):
        seen.append(address)
        return real(self, address)

    monkeypatch.setattr(socket.socket, "connect", record)
    return seen


@pytest.fixture()
def rest_scheme(monkeypatch):
    """The proxy scheme, pointed at the dead base URL."""
    monkeypatch.delenv("REFLECT_CREDENTIAL_SCHEME", raising=False)
    monkeypatch.delenv("REFLECT_USE_API", raising=False)
    monkeypatch.setenv("ANTHROPIC_BASE_URL", _DEAD_BASE_URL)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "dummy")


_ROOT_CONFTEST = Path(__file__).resolve().parents[3] / "conftest.py"


def _root_conftest():
    """The root conftest module pytest loaded (tests/ has its own)."""
    for module in list(sys.modules.values()):
        if getattr(module, "__file__", None) and \
                Path(module.__file__).resolve() == _ROOT_CONFTEST:
            return module
    raise AssertionError(f"{_ROOT_CONFTEST} is not loaded")


def _complete():
    llm = importlib.import_module("agent.lib.llm")
    return llm.complete("hi", model="claude-haiku-5-5", max_tokens=8,
                        timeout_s=5, max_retries=0)


def test_unstubbed_complete_is_refused_before_a_socket_opens(
        rest_scheme, connects, blocked_model_calls):
    with pytest.raises(Exception):
        _complete()
    urls = [url for url, _stack in blocked_model_calls]
    # Clear the list so the autouse check does not fail this test.
    blocked_model_calls.clear()
    assert urls == [f"{_DEAD_BASE_URL}/v1/messages"]
    assert connects == []


@pytest.mark.model_api
def test_a_test_marked_model_api_passes_the_guard(
        rest_scheme, connects, blocked_model_calls):
    with pytest.raises(Exception):
        _complete()
    assert blocked_model_calls == []
    # The request went on to the transport and tried the dead port.
    assert ("127.0.0.1", 9) in connects


@pytest.mark.parametrize("url", [
    "https://api.anthropic.com/v1/messages",
    "https://api.anthropic.com/v1/models",
    "https://openrouter.ai/api/v1/chat/completions",
    "https://api.openai.com/v1/chat/completions",
    "https://bedrock-runtime.us-east-1.amazonaws.com/model/x/invoke",
    "http://localhost:9000/v1/messages",
    "http://localhost:9000/v1/messages/count_tokens",
])
def test_model_api_urls_are_named(url):
    conftest = _root_conftest()
    assert conftest._is_model_api(httpx.URL(url))


@pytest.mark.parametrize("url", [
    "http://127.0.0.1:8790/inbox",
    "https://telemetry.reflecttech.ai/v1/events",
    "https://pypi.org/pypi/reflect-mcp/json",
])
def test_other_urls_pass(url):
    conftest = _root_conftest()
    assert not conftest._is_model_api(httpx.URL(url))
