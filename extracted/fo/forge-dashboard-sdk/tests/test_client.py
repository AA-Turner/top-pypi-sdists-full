"""Unit tests for the hand-written client wrapper: bearer-token
precedence and auth injection, against a fake transport
(rules/sdk-generation.md's "unit-test only the hand-written parts")."""

from __future__ import annotations

import asyncio

import httpx2
import pytest

from forge_dashboard import API_TOKEN_ENV_VAR, APIError, ForgeDashboardClient
from forge_dashboard.retry import AsyncRetryTransport, RetryConfig, RetryTransport


def _auth_echo_transport(got: dict[str, str | None]) -> httpx2.MockTransport:
    def handler(request: httpx2.Request) -> httpx2.Response:
        got["authorization"] = request.headers.get("authorization")
        return httpx2.Response(200, json={"version": "dev", "apiVersion": "v1"}, request=request)

    return httpx2.MockTransport(handler)


@pytest.mark.parametrize(
    ("env", "arg", "want"),
    [
        (None, "from-arg", "Bearer from-arg"),
        ("from-env", None, "Bearer from-env"),
        ("from-env", "from-arg", "Bearer from-arg"),
    ],
)
def test_api_token_precedence(monkeypatch: pytest.MonkeyPatch, env: str | None, arg: str | None, want: str) -> None:
    if env is not None:
        monkeypatch.setenv(API_TOKEN_ENV_VAR, env)
    else:
        monkeypatch.delenv(API_TOKEN_ENV_VAR, raising=False)

    got: dict[str, str | None] = {}
    httpx_client = httpx2.Client(base_url="https://example.test", transport=_auth_echo_transport(got))
    client = ForgeDashboardClient("https://example.test", api_token=arg, httpx_client=httpx_client)

    client.get_version()

    assert got["authorization"] == want


def test_no_auth_header_sent_when_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(API_TOKEN_ENV_VAR, raising=False)
    got: dict[str, str | None] = {}
    httpx_client = httpx2.Client(base_url="https://example.test", transport=_auth_echo_transport(got))
    client = ForgeDashboardClient("https://example.test", httpx_client=httpx_client)

    client.get_version()

    assert got["authorization"] is None


def test_status_returns_parsed_body() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, json={"phase": "ready", "version": "1.2.3"}, request=request)

    httpx_client = httpx2.Client(base_url="https://example.test", transport=httpx2.MockTransport(handler))
    client = ForgeDashboardClient("https://example.test", httpx_client=httpx_client)

    assert client.status().phase == "ready"


def test_astatus_returns_parsed_body() -> None:
    async def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, json={"phase": "ready", "version": "1.2.3"}, request=request)

    async_client = httpx2.AsyncClient(base_url="https://example.test", transport=httpx2.MockTransport(handler))
    client = ForgeDashboardClient("https://example.test", httpx_async_client=async_client)

    assert asyncio.run(client.astatus()).phase == "ready"


def test_status_raises_typeerror_for_undocumented_status() -> None:
    # 204 is undocumented for status (only 200 is), so the generated client
    # parses it to None -- status should raise a clear TypeError rather
    # than returning None typed as Status.
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(204, request=request)

    httpx_client = httpx2.Client(base_url="https://example.test", transport=httpx2.MockTransport(handler))
    client = ForgeDashboardClient("https://example.test", httpx_client=httpx_client)

    with pytest.raises(TypeError, match="unexpected status response body"):
        client.status()


def test_astatus_raises_typeerror_for_undocumented_status() -> None:
    async def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(204, request=request)

    async_client = httpx2.AsyncClient(base_url="https://example.test", transport=httpx2.MockTransport(handler))
    client = ForgeDashboardClient("https://example.test", httpx_async_client=async_client)

    with pytest.raises(TypeError, match="unexpected status response body"):
        asyncio.run(client.astatus())


def test_get_version_returns_parsed_body() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, json={"version": "1.2.3", "apiVersion": "v1"}, request=request)

    httpx_client = httpx2.Client(base_url="https://example.test", transport=httpx2.MockTransport(handler))
    client = ForgeDashboardClient("https://example.test", httpx_client=httpx_client)

    assert client.get_version().version == "1.2.3"
    assert client.get_version().api_version == "v1"


def test_aget_version_returns_parsed_body() -> None:
    async def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, json={"version": "1.2.3", "apiVersion": "v1"}, request=request)

    async_client = httpx2.AsyncClient(base_url="https://example.test", transport=httpx2.MockTransport(handler))
    client = ForgeDashboardClient("https://example.test", httpx_async_client=async_client)

    assert asyncio.run(client.aget_version()).version == "1.2.3"


def test_context_manager_closes_underlying_client() -> None:
    httpx_client = httpx2.Client(base_url="https://example.test")
    client = ForgeDashboardClient("https://example.test", httpx_client=httpx_client)

    with client:
        pass

    assert httpx_client.is_closed


def test_get_version_raises_api_error() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(500, json={"error": "boom"}, request=request)

    httpx_client = httpx2.Client(base_url="https://example.test", transport=httpx2.MockTransport(handler))
    client = ForgeDashboardClient("https://example.test", httpx_client=httpx_client)

    with pytest.raises(APIError) as exc_info:
        client.get_version()
    assert exc_info.value.status_code == 500


def test_get_version_without_a_session_raises_a_401_api_error() -> None:
    # /version needs a session and documents a 401 (the spec's Error body).
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(401, json={"error": "unauthorized"}, request=request)

    httpx_client = httpx2.Client(base_url="https://example.test", transport=httpx2.MockTransport(handler))
    client = ForgeDashboardClient("https://example.test", httpx_client=httpx_client)

    with pytest.raises(APIError) as exc_info:
        client.get_version()
    assert exc_info.value.status_code == 401


def test_aget_version_raises_api_error() -> None:
    async def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(500, json={"error": "boom"}, request=request)

    async_client = httpx2.AsyncClient(base_url="https://example.test", transport=httpx2.MockTransport(handler))
    client = ForgeDashboardClient("https://example.test", httpx_async_client=async_client)

    with pytest.raises(APIError):
        asyncio.run(client.aget_version())


def test_close_closes_sync_client() -> None:
    httpx_client = httpx2.Client(base_url="https://example.test")
    client = ForgeDashboardClient("https://example.test", httpx_client=httpx_client)

    client.close()

    assert httpx_client.is_closed


def test_aclose_closes_async_client() -> None:
    async_client = httpx2.AsyncClient(base_url="https://example.test")
    client = ForgeDashboardClient("https://example.test", httpx_async_client=async_client)

    asyncio.run(client.aclose())

    assert async_client.is_closed


def test_async_context_manager_closes_underlying_client() -> None:
    async_client = httpx2.AsyncClient(base_url="https://example.test")
    client = ForgeDashboardClient("https://example.test", httpx_async_client=async_client)

    async def run() -> None:
        async with client:
            pass

    asyncio.run(run())

    assert async_client.is_closed


def test_default_construction_wires_base_url_auth_and_retry() -> None:
    # No httpx_client/httpx_async_client override -- proves the default
    # sync AND async clients are wired up correctly (base URL, bearer
    # token, and the given retry config on the retry transport), not just
    # that *a* retry transport of *some* config gets attached.
    retry = RetryConfig(max_retries=7, base_seconds=0.5)
    client = ForgeDashboardClient("https://example.test", api_token="tok123", retry=retry)  # noqa: S106

    sync_client = client.raw.get_httpx_client()
    assert sync_client.base_url == httpx2.URL("https://example.test")
    assert sync_client.headers.get("authorization") == "Bearer tok123"
    sync_transport = sync_client._transport
    assert isinstance(sync_transport, RetryTransport)
    assert sync_transport._retry == retry

    async_client = client.raw.get_async_httpx_client()
    assert async_client.base_url == httpx2.URL("https://example.test")
    assert async_client.headers.get("authorization") == "Bearer tok123"
    async_transport = async_client._transport
    assert isinstance(async_transport, AsyncRetryTransport)
    assert async_transport._retry == retry


def test_raise_on_unexpected_status_true_raises_instead_of_returning_none() -> None:
    from forge_dashboard._generated import errors as generated_errors

    def handler(request: httpx2.Request) -> httpx2.Response:
        # 204 is undocumented for getVersion (only 200 is) -- with the
        # default raise_on_unexpected_status=False this parses to None;
        # with it explicitly True the generated client should raise
        # instead.
        return httpx2.Response(204, request=request)

    httpx_client = httpx2.Client(base_url="https://example.test", transport=httpx2.MockTransport(handler))
    client = ForgeDashboardClient("https://example.test", httpx_client=httpx_client, raise_on_unexpected_status=True)

    with pytest.raises(generated_errors.UnexpectedStatus):
        client.get_version()


def test_get_version_raises_typeerror_for_undocumented_status() -> None:
    # 204 is undocumented for getVersion (only 200 is), so the generated
    # client parses it to None -- get_version should raise a clear
    # TypeError rather than returning None typed as Version.
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(204, request=request)

    httpx_client = httpx2.Client(base_url="https://example.test", transport=httpx2.MockTransport(handler))
    client = ForgeDashboardClient("https://example.test", httpx_client=httpx_client)

    with pytest.raises(TypeError, match="unexpected getVersion response body"):
        client.get_version()


def test_aget_version_raises_typeerror_for_undocumented_status() -> None:
    async def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(204, request=request)

    async_client = httpx2.AsyncClient(base_url="https://example.test", transport=httpx2.MockTransport(handler))
    client = ForgeDashboardClient("https://example.test", httpx_async_client=async_client)

    with pytest.raises(TypeError, match="unexpected getVersion response body"):
        asyncio.run(client.aget_version())
