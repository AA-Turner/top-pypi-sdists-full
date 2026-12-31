"""get_provider_tokens: 登録した接続先の ID ごとのトークンの取得。"""
import httpx
import pytest

from agenticstar_platform.auth.client import AgenticStarAuthClient
from agenticstar_platform.auth.config import AgenticStarAuthConfig
from agenticstar_platform.auth.exceptions import AuthNotFoundError


def _client(handler):
    client = AgenticStarAuthClient(AgenticStarAuthConfig.create(base_url="https://auth.example.com", api_key="k"))
    client._http_client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return client


async def test_request_and_raw_answer():
    import json

    seen = []
    answer = {"tokens": {"p1": {"access_token": "t"}}, "errors": {"p2": {"code": "NOT_CONNECTED"}}}

    def _handler(request):
        seen.append((request.method, request.url.path, json.loads(request.content)))
        return httpx.Response(200, json=answer)

    client = _client(_handler)
    assert await client.get_provider_tokens("u1", ["p1", "p2"], {"p1": "ab"}) == answer
    await client.get_provider_tokens("u1", ["p1"])
    path = "/api/v1/oauth/mcp/provider-tokens"
    assert seen == [
        ("POST", path, {"user_id": "u1", "provider_ids": ["p1", "p2"], "rejected_token_sha256": {"p1": "ab"}}),
        ("POST", path, {"user_id": "u1", "provider_ids": ["p1"]}),
    ]


async def test_failures_are_raised():
    client = _client(lambda request: httpx.Response(404))
    with pytest.raises(AuthNotFoundError):
        await client.get_provider_tokens("u1", ["p1"])
    for args in (("", ["p1"]), ("u1", [])):
        with pytest.raises(ValueError):
            await client.get_provider_tokens(*args)
