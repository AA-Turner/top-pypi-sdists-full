"""The real-provider trace gate waits for projected fields with a deadline."""

from __future__ import annotations

import httpx
import pytest

from tests.real_models.test_real_provider_twins import _get_trace


def test_trace_read_waits_past_404_and_incomplete_spans() -> None:
    bodies = [
        (404, {}),
        (200, {"spans": []}),
        (200, {"spans": [{"span_type": "predict"}]}),
    ]
    calls = 0

    def respond(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        status, body = bodies[min(calls, len(bodies) - 1)]
        calls += 1
        return httpx.Response(status, json=body)

    with httpx.Client(base_url="https://example.test", transport=httpx.MockTransport(respond)) as client:
        data = _get_trace(client, "trace-one", lambda trace: bool(trace.get("spans")), timeout=0.5, interval=0.01)

    assert calls == 3
    assert data["spans"] == [{"span_type": "predict"}]


def test_trace_read_waits_for_token_fields() -> None:
    responses = [
        {"spans": [{"span_type": "lm_call", "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}]},
        {"spans": [{"span_type": "lm_call", "prompt_tokens": 2, "completion_tokens": 3, "total_tokens": 5}]},
    ]
    calls = 0

    def respond(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        body = responses[min(calls, len(responses) - 1)]
        calls += 1
        return httpx.Response(200, json=body)

    def ready(trace: dict) -> bool:
        lm_spans = [span for span in trace["spans"] if span["span_type"] == "lm_call"]
        return bool(lm_spans) and all(
            span["prompt_tokens"] > 0
            and span["completion_tokens"] > 0
            and span["total_tokens"] == span["prompt_tokens"] + span["completion_tokens"]
            for span in lm_spans
        )

    with httpx.Client(base_url="https://example.test", transport=httpx.MockTransport(respond)) as client:
        data = _get_trace(client, "trace-two", ready, timeout=0.5, interval=0.01)

    assert calls == 2
    assert data["spans"][0]["total_tokens"] == 5


@pytest.mark.parametrize("status,body", [(404, {}), (200, {"spans": []})])
def test_trace_read_fails_when_projection_never_arrives(status: int, body: dict) -> None:
    with httpx.Client(
        base_url="https://example.test",
        transport=httpx.MockTransport(lambda _request: httpx.Response(status, json=body)),
    ) as client:
        with pytest.raises(AssertionError, match="trace-three.*0.05"):
            _get_trace(client, "trace-three", lambda trace: bool(trace.get("spans")), timeout=0.05, interval=0.01)
