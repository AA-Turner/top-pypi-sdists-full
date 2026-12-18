"""An LM call stores a Responses API reply without the request it copies back.

The Responses API repeats the request's ``instructions`` and ``tools`` in its
reply, and DSPy 3.5 keeps the reply in ``provider_data``. The request is already
on the span, so the SDK drops the copies and keeps what the provider decided.
These tests drive the callback hooks with serialized replies in the shapes DSPy
hands them.
"""

from __future__ import annotations

import copy
import typing
from unittest import mock

import pytest

pytest.importorskip("dspy")

import dspy
from dspy.utils import dummies

from cmpnd import configuration, context
from tests import _traced_run


@pytest.fixture(autouse=True)
def _configured():
    configuration.configure(api_key="test_key", endpoint="http://localhost:8000")
    yield
    context.clear_context()
    configuration._config = None


INSTRUCTIONS = "Your input fields are:\n1. `request` (str)\n" + "Find a time that suits everyone. " * 40
TOOLS = [
    {
        "type": "function",
        "name": "directory_search",
        "description": "Look someone up.",
        "parameters": {"type": "object"},
    },
    {"type": "function", "name": "gmail_search", "description": "Search the inbox.", "parameters": {"type": "object"}},
]
OUTPUT = [{"type": "function_call", "name": "directory_search", "arguments": '{"query": "Ana"}', "call_id": "call_1"}]
USAGE = {"input_tokens": 9196, "output_tokens": 81, "total_tokens": 9277}


def _responses_reply() -> dict[str, typing.Any]:
    """A DSPy 3.5 LM reply from the Responses API, serialized, as a hosted run receives it."""
    return {
        "id": "resp_1",
        "model": "openai/gpt-6-luna",
        "message": {"role": "assistant", "parts": [{"type": "text", "text": ""}]},
        "finish_reason": "tool_call",
        "usage": USAGE,
        "provider_data": {
            "object": "response",
            "id": "resp_1",
            "status": "completed",
            "model": "gpt-6-luna",
            "instructions": INSTRUCTIONS,
            "tools": TOOLS,
            "output": OUTPUT,
            "usage": USAGE,
            "reasoning": {"effort": "low", "summary": "detailed"},
            "service_tier": "default",
            "content_filters": [{"blocked": False}],
            "egress_call_id": "egc_1",
        },
    }


def _stored_outputs(reply: typing.Any) -> dict[str, typing.Any]:
    """The outputs the callback stores on an LM call whose reply is ``reply``."""
    callback = _traced_run.make_callback()
    exp = _traced_run.CaptureExporter()
    lm = dummies.DummyLM([])
    request = {"prompt": {"model": "openai/gpt-6-luna", "system": INSTRUCTIONS, "messages": [], "tools": TOOLS}}
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exp):
        callback.on_module_start(call_id="root", instance=dspy.Module(), inputs={"request": "Book a loop."})
        callback.on_lm_start(call_id="lm", instance=lm, inputs=request)
        callback.on_lm_end(call_id="lm", outputs=reply, exception=None)
        callback.on_module_end(call_id="root", outputs={"answer": "done"}, exception=None)
    (lm_span,) = _traced_run.of_type(exp.wire(), "lm_call")
    return lm_span["outputs"]


def test_a_responses_reply_is_stored_without_the_request_it_echoes():
    stored = _stored_outputs(_responses_reply())["provider_data"]

    assert "instructions" not in stored
    assert "tools" not in stored


def test_a_responses_reply_keeps_what_the_provider_decided():
    stored = _stored_outputs(_responses_reply())

    expected = _responses_reply()
    del expected["provider_data"]["instructions"], expected["provider_data"]["tools"]
    assert stored == expected


def test_the_reply_dspy_returns_keeps_its_echo():
    """The SDK drops the echo from what it stores, never from the program's own reply."""
    reply = _responses_reply()
    before = copy.deepcopy(reply)

    _stored_outputs(reply)

    assert reply == before


def test_a_chat_completions_reply_is_stored_whole():
    reply = _responses_reply()
    reply["provider_data"]["object"] = "chat.completion"

    assert _stored_outputs(reply) == reply


def test_a_reply_without_provider_data_is_stored_whole():
    reply = {"message": {"role": "assistant", "parts": [{"type": "text", "text": "done"}]}, "usage": USAGE}

    assert _stored_outputs(reply) == reply
