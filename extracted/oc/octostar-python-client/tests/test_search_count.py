"""TEAM-10008: the SDK count helpers count through one size-0 _msearch search."""

import asyncio
import json
from typing import Callable

import httpx
import pytest

from octostar.client import AuthenticatedClient
from octostar.utils.exceptions import ApiConnectionError
from octostar.utils.search import count

ONTOLOGY = "os_ontology_v1"
TOKEN = "sdk-count-test-token"
SHARDS = {"total": 1, "successful": 1, "skipped": 0, "failed": 0}
QUERY = {"query": {"term": {"document_fields.entity_type.keyword": "person"}}}

Serve = Callable[[httpx.Response], list[httpx.Request]]


def _search_item(**overrides: object) -> dict:
    return {
        "took": 1,
        "timed_out": False,
        "_shards": SHARDS,
        "hits": {"total": {"value": 7, "relation": "eq"}, "max_score": None, "hits": []},
        "status": 200,
        **overrides,
    }


@pytest.fixture
def sdk_client() -> AuthenticatedClient:
    return AuthenticatedClient(
        base_url="http://api.invalid",
        headers={"x-ontology": ONTOLOGY},
        fixed_token=TOKEN,
        timeout=5.0,
        verify_ssl=True,
        raise_on_unexpected_status=False,
        follow_redirects=False,
    )


@pytest.fixture
def serve(monkeypatch: pytest.MonkeyPatch) -> Serve:
    """Answer every SDK request with one response, record the requests, and try each call once."""
    requests: list[httpx.Request] = []

    def install(response: httpx.Response) -> list[httpx.Request]:
        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return response

        transport = httpx.MockTransport(handler)
        sync_client, async_client = httpx.Client, httpx.AsyncClient
        monkeypatch.setattr(httpx, "Client", lambda: sync_client(transport=transport))
        monkeypatch.setattr(httpx, "AsyncClient", lambda: async_client(transport=transport))
        retry_strategy = count.network_retry_strategy
        monkeypatch.setattr(count, "network_retry_strategy", lambda: retry_strategy(retries=1))
        return requests

    return install


def _call(mode: str, client: AuthenticatedClient) -> dict:
    if mode == "sync":
        return count.sync(QUERY, client=client)
    return asyncio.run(count.asyncio(QUERY, client=client))


@pytest.mark.parametrize("mode", ["sync", "asyncio"])
def test_count_sends_one_size_zero_msearch_and_returns_the_exact_total(
    serve: Serve, sdk_client: AuthenticatedClient, mode: str
) -> None:
    requests = serve(httpx.Response(200, json={"took": 1, "responses": [_search_item()]}))

    assert _call(mode, sdk_client) == {"count": 7, "_shards": SHARDS}
    (request,) = requests
    assert request.url.path == f"/api/v1/search_api/{ONTOLOGY}/_msearch"
    assert request.headers["content-type"] == "application/x-ndjson"
    assert request.headers["authorization"] == f"Bearer {TOKEN}"
    assert request.headers["x-ontology"] == ONTOLOGY
    header, body, end = request.content.decode().split("\n")
    assert (json.loads(header), json.loads(body), end) == ({}, {**QUERY, "size": 0, "track_total_hits": True}, "")


@pytest.mark.parametrize("mode", ["sync", "asyncio"])
@pytest.mark.parametrize(
    ("status", "content"),
    [
        pytest.param(400, {"json": {"detail": "bad query"}}, id="http-error"),
        pytest.param(200, {"text": "not json"}, id="invalid-json"),
        pytest.param(200, {"json": {"took": 1}}, id="missing-responses"),
        pytest.param(
            200,
            {"json": {"responses": [{"error": {"type": "query_shard_exception"}, "status": 400}]}},
            id="search-error",
        ),
        pytest.param(200, {"json": {"responses": [_search_item(status=500)]}}, id="search-status"),
        pytest.param(200, {"json": {"responses": [_search_item(timed_out=True)]}}, id="timed-out"),
        pytest.param(200, {"json": {"responses": [_search_item(terminated_early=True)]}}, id="terminated-early"),
    ],
)
def test_count_raises_when_the_search_fails(
    serve: Serve, sdk_client: AuthenticatedClient, mode: str, status: int, content: dict
) -> None:
    serve(httpx.Response(status, **content))

    with pytest.raises(ApiConnectionError, match="^count failed"):
        _call(mode, sdk_client)
