"""The live suites' HTTP client reaches each route where the platform serves it."""

from __future__ import annotations

import httpx
import pytest

from cmpnd_ingest import endpoints
from tests._platform_http import PlatformHTTP

SPLIT = endpoints.Addresses(app="https://app.example", api="https://api.example", ingest="https://ingest.example")


@pytest.mark.parametrize(
    ("method", "path", "want"),
    [
        ("GET", "/api/v1/deployments/d_x", "https://api.example/api/v1/deployments/d_x?limit=1"),
        ("POST", "/api/v1/traces/search", "https://api.example/api/v1/traces/search?limit=1"),
        ("PUT", "/api/v1/optimizations/op_x", "https://ingest.example/api/v1/optimizations/op_x?limit=1"),
    ],
)
def test_each_route_goes_to_the_address_that_serves_it(
    monkeypatch: pytest.MonkeyPatch, method: str, path: str, want: str
) -> None:

    def stated(app: str, api_key: str | None) -> endpoints.Addresses:
        return SPLIT

    monkeypatch.setattr(endpoints, "_resolve", stated)
    sent: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        return httpx.Response(200, json={})

    with PlatformHTTP("https://app.example", "key", transport=httpx.MockTransport(answer)) as client:
        getattr(client, method.lower())(path, params={"limit": 1})

    assert [(str(r.url), r.headers["X-API-Key"]) for r in sent] == [(want, "key")]
