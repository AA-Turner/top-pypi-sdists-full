"""The advisory LLM code review, against a fake API client. No network."""

import json
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

from fakes import CONFIG
from lazaret_ml.config import Secrets
from lazaret_ml.review import (
    DIGITALOCEAN_URL,
    FALLBACK_BETA,
    KEY_NAME,
    AnthropicReviewer,
    OpenAIReviewer,
    ReviewError,
    make_reviewer,
    parse_verdict,
    prompt,
)

FILES = {"modeling_x.py": "import torch\n", "configuration_x.py": "X = 1\n"}
VERDICT = {
    "verdict": "suspicious",
    "summary": "Reads an environment variable.",
    "findings": [{"path": "modeling_x.py", "severity": "medium", "issue": "reads HF_TOKEN"}],
}


def response(
    text: str | None = json.dumps(VERDICT), stop_reason: str = "end_turn", category: str = ""
) -> SimpleNamespace:
    blocks = [SimpleNamespace(type="thinking", thinking="")]
    if text is not None:
        blocks.append(SimpleNamespace(type="text", text=text))
    details = SimpleNamespace(category=category) if category else None
    return SimpleNamespace(content=blocks, stop_reason=stop_reason, stop_details=details)


class FakeClient:
    def __init__(self, result: Any = None, error: Exception | None = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self._result = result if result is not None else response()
        self._error = error
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        if self._error is not None:
            raise self._error
        return self._result


def reviewer(client: FakeClient) -> AnthropicReviewer:
    return AnthropicReviewer("claude-opus-5-5", "sk-test", client=client)


def test_review_returns_the_verdict() -> None:
    verdict = reviewer(FakeClient()).review("org/model", "abc", FILES)
    assert verdict.verdict == "suspicious"
    assert verdict.findings[0].issue == "reads HF_TOKEN"


def test_review_request_uses_structured_output_and_fallbacks() -> None:
    client = FakeClient()
    reviewer(client).review("org/model", "abc", FILES)
    [call] = client.calls
    assert call["model"] == "claude-opus-5-5"
    assert call["betas"] == [FALLBACK_BETA]
    assert call["fallbacks"] == "default"
    assert call["output_config"]["format"]["type"] == "json_schema"
    assert call["output_config"]["format"]["schema"]["required"] == [
        "verdict",
        "summary",
        "findings",
    ]
    assert "untrusted data" in call["system"]
    [message] = call["messages"]
    assert message["role"] == "user"
    assert "import torch" in message["content"]
    assert "org/model at commit abc" in message["content"]


def test_prompt_marks_files_with_a_marker_the_code_cannot_guess() -> None:
    first, second = prompt("o/m", "c", FILES), prompt("o/m", "c", FILES)
    assert first != second
    assert first.index('path="configuration_x.py"') < first.index('path="modeling_x.py"')


def test_refusal_is_an_error() -> None:
    client = FakeClient(response(text=None, stop_reason="refusal", category="cyber"))
    with pytest.raises(ReviewError, match=r"declined to review \(cyber\)"):
        reviewer(client).review("o/m", "c", FILES)


def test_cut_off_review_is_an_error() -> None:
    with pytest.raises(ReviewError, match="token limit"):
        reviewer(FakeClient(response(stop_reason="max_tokens"))).review("o/m", "c", FILES)


def test_no_answer_is_an_error() -> None:
    with pytest.raises(ReviewError, match="no answer"):
        reviewer(FakeClient(response(text=None))).review("o/m", "c", FILES)


@pytest.mark.parametrize(
    "text",
    ["not json", json.dumps({"verdict": "fine", "summary": "", "findings": []}), "[]"],
)
def test_unparseable_verdict_is_an_error(text: str) -> None:
    with pytest.raises(ReviewError, match="not a valid verdict"):
        parse_verdict(text)


class StatusError(Exception):
    status_code = 401


def test_api_error_never_shows_its_message() -> None:
    client = FakeClient(error=StatusError("invalid x-api-key sk-test"))
    with pytest.raises(ReviewError) as caught:
        reviewer(client).review("o/m", "c", FILES)
    assert str(caught.value) == "the review API failed: StatusError (HTTP 401)"
    assert "sk-test" not in str(caught.value)


def test_make_reviewer_needs_the_key() -> None:
    config = CONFIG.model_copy(update={"review_model": "anthropic/claude-opus-5-5"})
    with pytest.raises(ReviewError, match=f"{KEY_NAME} is not set"):
        make_reviewer(config, Secrets())


@pytest.mark.parametrize(
    ("model", "message"),
    [
        (None, "no review_model is set"),
        ("claude-opus-5-5", "is not <provider>/<model>"),
        (
            "other/model",
            "provider 'other' is not supported \\(supported: anthropic, openai, digitalocean\\)",
        ),
    ],
)
def test_make_reviewer_setup_errors(model: str | None, message: str) -> None:
    config = CONFIG.model_copy(update={"review_model": model})
    with pytest.raises(ReviewError, match=message):
        make_reviewer(config, Secrets({KEY_NAME: "k"}))


def test_make_reviewer_builds_the_anthropic_reviewer() -> None:
    config = CONFIG.model_copy(update={"review_model": "anthropic/claude-opus-5-5"})
    made = make_reviewer(config, Secrets({KEY_NAME: "k"}))
    assert made.name == "anthropic/claude-opus-5-5"


def openai_reviewer(handler: Any, seen: list[httpx.Request] | None = None) -> OpenAIReviewer:
    def record(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(request)
        result: httpx.Response = handler(request)
        return result

    client = httpx.Client(transport=httpx.MockTransport(record))
    return OpenAIReviewer("gpt-test", "sk-openai-test", client=client)


def completion(
    content: str | None = json.dumps(VERDICT), refusal: str | None = None, reason: str = "stop"
) -> httpx.Response:
    message = {"role": "assistant", "content": content, "refusal": refusal}
    return httpx.Response(200, json={"choices": [{"message": message, "finish_reason": reason}]})


def test_openai_review_returns_the_verdict() -> None:
    seen: list[httpx.Request] = []
    verdict = openai_reviewer(lambda _: completion(), seen).review("org/model", "abc", FILES)
    assert verdict.verdict == "suspicious"
    [request] = seen
    assert str(request.url) == "https://api.openai.com/v1/chat/completions"
    assert request.headers["authorization"] == "Bearer sk-openai-test"
    body = json.loads(request.content)
    assert body["model"] == "gpt-test"
    assert body["response_format"]["type"] == "json_schema"
    assert body["response_format"]["json_schema"]["strict"] is True
    assert [m["role"] for m in body["messages"]] == ["system", "user"]
    assert "import torch" in body["messages"][1]["content"]


@pytest.mark.parametrize(
    ("reply", "message"),
    [
        (completion(content=None, refusal="no"), "declined to review"),
        (completion(reason="length"), "token limit"),
        (completion(content=""), "no answer"),
        (completion(content="not json"), "not a valid verdict"),
        (httpx.Response(200, text="<html>"), "does not parse"),
        (httpx.Response(200, json={"choices": []}), "does not parse"),
        (httpx.Response(401, json={"error": {"message": "bad key sk-openai-test"}}), "HTTP 401"),
        (httpx.Response(500), "HTTP 500"),
    ],
)
def test_openai_review_errors(reply: httpx.Response, message: str) -> None:
    with pytest.raises(ReviewError, match=message) as caught:
        openai_reviewer(lambda _: reply).review("o/m", "c", FILES)
    assert "sk-openai-test" not in str(caught.value)


def test_openai_unreachable_is_an_error() -> None:
    def fail(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route", request=request)

    with pytest.raises(ReviewError, match="the review API failed: ConnectError"):
        openai_reviewer(fail).review("o/m", "c", FILES)


def test_make_reviewer_builds_the_openai_reviewer() -> None:
    config = CONFIG.model_copy(update={"review_model": "openai/gpt-5.5"})
    assert make_reviewer(config, Secrets({KEY_NAME: "k"})).name == "openai/gpt-5.5"


def test_make_reviewer_builds_the_digitalocean_reviewer() -> None:
    config = CONFIG.model_copy(update={"review_model": "digitalocean/openai-gpt-oss-120b"})
    made = make_reviewer(config, Secrets({KEY_NAME: "k"}))
    assert made.name == "digitalocean/openai-gpt-oss-120b"


def test_digitalocean_review_uses_its_endpoint() -> None:
    seen: list[httpx.Request] = []

    def record(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return completion()

    client = httpx.Client(transport=httpx.MockTransport(record))
    reviewer = OpenAIReviewer(
        "some-model", "do-key", client=client, url=DIGITALOCEAN_URL, provider="digitalocean"
    )
    assert reviewer.review("org/model", "abc", FILES).verdict == "suspicious"
    assert str(seen[0].url) == "https://inference.do-ai.run/v1/chat/completions"
    assert seen[0].headers["authorization"] == "Bearer do-key"
    assert json.loads(seen[0].content)["model"] == "some-model"


def test_a_refused_digitalocean_key_fails_without_the_key() -> None:
    client = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(401)))
    reviewer = OpenAIReviewer(
        "m", "secret-do-key", client=client, url=DIGITALOCEAN_URL, provider="digitalocean"
    )
    with pytest.raises(ReviewError, match="HTTP 401") as raised:
        reviewer.review("org/model", "abc", FILES)
    assert "secret-do-key" not in str(raised.value)
