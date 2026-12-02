import httpx
import pytest
from mistralai.client.utils import BackoffStrategy, RetryConfig

from mistralai.evaluations import Mistral
from mistralai.evaluations.optimization import reflection
from mistralai.evaluations.optimization.reflection import LLMMutator

# Near-zero backoff so the retry loop is exercised without sleeping seconds.
_FAST_RETRY = RetryConfig(
    strategy="backoff",
    backoff=BackoffStrategy(initial_interval=1, max_interval=5, exponent=1.0, max_elapsed_time=10_000),
    retry_connection_errors=True,
)


def _completion_body(content: str) -> dict:
    return {
        "id": "cmpl-1",
        "object": "chat.completion",
        "created": 1700000000,
        "model": "mistral-small-latest",
        "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
    }


@pytest.mark.asyncio
async def test_mutator_completion_retries_transient_429(monkeypatch: pytest.MonkeyPatch) -> None:
    """The mutator's own inference calls retry a passing 429 so a burst doesn't abort the search."""
    monkeypatch.setattr(reflection, "_INFERENCE_RETRY", _FAST_RETRY)
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] <= 2:
            return httpx.Response(429, json={"detail": "rate limited"})
        return httpx.Response(200, json=_completion_body("diagnosis"))

    client = Mistral(api_key="test-key", async_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    mutator = LLMMutator(client, "mistral-small-latest", "mistral-small-latest")

    out = await mutator._complete("mistral-small-latest", "system", "user")

    assert out == "diagnosis"
    assert calls["n"] == 3  # 2 retried 429s + 1 success
