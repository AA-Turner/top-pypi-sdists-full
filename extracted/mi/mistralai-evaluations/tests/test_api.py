import types
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from mistralai.evaluations import Mistral
from mistralai.evaluations._api import (
    ObservabilityAPIError,
    ObservabilityUnknownOutcomeError,
    _ObservabilityAPI,
)


def _make_api() -> _ObservabilityAPI:
    return _ObservabilityAPI(base_url="https://api.test.ai", api_key="test-key", http_client=None)


def _make_response(status_code: int, json_body: dict | None = None) -> httpx.Response:
    body = json_body or {}
    return httpx.Response(
        status_code=status_code,
        json=body,
        request=httpx.Request("GET", "https://api.test.ai/test"),
    )


# --- DELETE requests: retried on 429/5xx, never re-sent after a network error ---


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_delete_accepts_an_empty_204(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=httpx.Response(204))

    await api._delete(mock_client, "/evaluation-runs_v2/run-1")

    mock_client.request.assert_called_once()
    assert mock_client.request.call_args.args[:2] == (
        "DELETE",
        "https://api.test.ai/v1/observability/evaluation-runs_v2/run-1",
    )


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_delete_retries_on_429_and_server_error(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(side_effect=[_make_response(429), _make_response(503), httpx.Response(204)])

    await api._delete(mock_client, "/projects/my-project")

    assert mock_client.request.call_count == 3


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_delete_does_not_retry_on_network_error(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(side_effect=[httpx.ConnectError("connection refused"), httpx.Response(204)])

    with pytest.raises(httpx.ConnectError):
        await api._delete(mock_client, "/projects/my-project")

    mock_client.request.assert_called_once()
    mock_sleep.assert_not_called()


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_delete_raises_on_404_without_retry(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=_make_response(404, {"detail": "Not found"}))

    with pytest.raises(ObservabilityAPIError):
        await api._delete(mock_client, "/projects/my-project")

    mock_client.request.assert_called_once()


# --- GET requests: retry on server errors and network errors ---


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_get_succeeds_without_retry(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=_make_response(200, {"slug": "my-project"}))

    result = await api._get(mock_client, "/projects/my-project")

    assert result == {"slug": "my-project"}
    mock_client.request.assert_called_once()
    mock_sleep.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [500, 502, 503, 504])
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_get_retries_on_server_error(mock_sleep: AsyncMock, status_code: int) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(
        side_effect=[
            _make_response(status_code),
            _make_response(status_code),
            _make_response(status_code),
            _make_response(200, {"ok": True}),
        ]
    )

    result = await api._get(mock_client, "/test")

    assert result == {"ok": True}
    assert mock_client.request.call_count == 4
    assert mock_sleep.call_count == 3


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_get_retries_on_429_rate_limit(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(
        side_effect=[
            _make_response(429),
            _make_response(200, {"ok": True}),
        ]
    )

    result = await api._get(mock_client, "/test")

    assert result == {"ok": True}
    assert mock_client.request.call_count == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("exception", [httpx.ReadTimeout("read timed out"), httpx.ConnectError("connection refused")])
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_get_retries_on_network_error(mock_sleep: AsyncMock, exception: Exception) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(
        side_effect=[
            exception,
            _make_response(200, {"ok": True}),
        ]
    )

    result = await api._get(mock_client, "/test")

    assert result == {"ok": True}
    assert mock_client.request.call_count == 2
    mock_sleep.assert_called_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [403, 404, 422])
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_get_no_retry_on_client_error(mock_sleep: AsyncMock, status_code: int) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=_make_response(status_code))

    with pytest.raises(ObservabilityAPIError):
        await api._get(mock_client, "/test")

    mock_client.request.assert_called_once()
    mock_sleep.assert_not_called()


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_get_raises_after_all_retries_exhausted(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=_make_response(503))

    with pytest.raises(ObservabilityAPIError, match="status 503"):
        await api._get(mock_client, "/test")

    assert mock_client.request.call_count == 4
    assert mock_sleep.call_count == 3


# --- POST requests: retry on server errors only, NOT on network errors ---


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_post_retries_on_server_error(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(
        side_effect=[
            _make_response(503),
            _make_response(201, {"id": "run-123"}),
        ]
    )

    status, data = await api._post(mock_client, "/runs", {"name": "test"})

    assert status == 201
    assert data == {"id": "run-123"}
    assert mock_client.request.call_count == 2
    mock_sleep.assert_called_once()


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_post_retries_on_429_rate_limit(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(
        side_effect=[
            _make_response(429),
            _make_response(201, {"id": "run-123"}),
        ]
    )

    status, data = await api._post(mock_client, "/runs", {"name": "test"})

    assert status == 201
    assert data == {"id": "run-123"}
    assert mock_client.request.call_count == 2
    mock_sleep.assert_called_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [500, 502, 503, 504, 520])
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_post_without_server_error_retry_raises_unknown_outcome(mock_sleep: AsyncMock, status_code: int) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=_make_response(status_code))

    with pytest.raises(ObservabilityUnknownOutcomeError) as exc_info:
        await api._post(mock_client, "/runs", {"name": "test"}, retry_on_server_error=False)

    assert exc_info.value.status_code == status_code
    mock_client.request.assert_called_once()
    mock_sleep.assert_not_called()


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_post_sends_payload_and_returns_status_and_body(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=_make_response(201, {"id": "run-123"}))

    status, data = await api._post(mock_client, "/runs", {"name": "test"})

    assert status == 201
    assert data == {"id": "run-123"}
    mock_client.request.assert_called_once()
    request_call = mock_client.request.call_args
    assert request_call.args[0] == "POST"
    assert request_call.kwargs["json"] == {"name": "test"}
    mock_sleep.assert_not_called()


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_post_does_not_retry_on_network_error(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(side_effect=httpx.ReadTimeout("read timed out"))

    with pytest.raises(httpx.ReadTimeout):
        await api._post(mock_client, "/runs", {"name": "test"})

    mock_client.request.assert_called_once()
    mock_sleep.assert_not_called()


# --- PATCH requests: same retry behavior as POST, without status return ---


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_patch_retries_on_server_error(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(
        side_effect=[
            _make_response(503),
            _make_response(200, {"slug": "my-eval"}),
        ]
    )

    data = await api._patch(mock_client, "/evaluations_v2/my-eval", {"description": None})

    assert data == {"slug": "my-eval"}
    assert mock_client.request.call_count == 2
    mock_sleep.assert_called_once()


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_patch_sends_payload_and_returns_body(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=_make_response(200, {"slug": "my-eval"}))

    result = await api._patch(mock_client, "/evaluations_v2/my-eval", {"description": None})

    assert result == {"slug": "my-eval"}
    mock_client.request.assert_called_once()
    request_call = mock_client.request.call_args
    assert request_call.args[0] == "PATCH"
    assert request_call.kwargs["json"] == {"description": None}
    mock_sleep.assert_not_called()


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_patch_does_not_retry_on_network_error(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(side_effect=httpx.ReadTimeout("read timed out"))

    with pytest.raises(httpx.ReadTimeout):
        await api._patch(mock_client, "/evaluations_v2/my-eval", {"description": None})

    mock_client.request.assert_called_once()
    mock_sleep.assert_not_called()


# --- from_client: API key resolution ---


class _FakeSecurity:
    def __init__(self, api_key: str | None) -> None:
        self.api_key = api_key


def _make_client(security: object, async_client: object = None) -> object:
    sdk_configuration = types.SimpleNamespace(
        security=security,
        async_client=async_client,
        get_server_details=lambda: ("https://api.test.ai", {}),
    )
    return types.SimpleNamespace(sdk_configuration=sdk_configuration)


def test_from_client_prefers_client_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MISTRAL_API_KEY", "env-key")
    api = _ObservabilityAPI.from_client(_make_client(_FakeSecurity("client-key")))
    assert api._api_key == "client-key"


def test_from_client_resolves_callable_security(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    api = _ObservabilityAPI.from_client(_make_client(lambda: _FakeSecurity("callable-key")))
    assert api._api_key == "callable-key"


def test_from_client_falls_back_to_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MISTRAL_API_KEY", "env-key")
    api = _ObservabilityAPI.from_client(_make_client(None))
    assert api._api_key == "env-key"


def test_from_client_raises_without_any_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    with pytest.raises(ValueError, match="No API key found"):
        _ObservabilityAPI.from_client(_make_client(None))


def test_from_client_raises_without_key_when_http_client_has_no_request_hook(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    with pytest.raises(ValueError, match="No API key found.*request hook"):
        _ObservabilityAPI.from_client(_make_client(None, async_client=httpx.AsyncClient()))


def test_from_client_raises_without_key_when_request_hooks_set_no_authorization(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def add_metadata(request: httpx.Request) -> None:
        request.headers["x-client-metadata"] = "workflows"

    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    async_client = httpx.AsyncClient(event_hooks={"request": [add_metadata]})
    with pytest.raises(ValueError, match="No API key found"):
        _ObservabilityAPI.from_client(_make_client(None, async_client=async_client))


class AsyncTokenProviderHook:
    """Stands in for the workflows SDK hook of the same name, which sets the worker's token on each request."""

    def __init__(self, token: str) -> None:
        self._token = token

    async def __call__(self, request: httpx.Request) -> None:
        request.headers["Authorization"] = f"Bearer {self._token}"


def _service_account_client(seen: list[httpx.Request], token: str = "sa-token") -> httpx.AsyncClient:
    set_authorization = AsyncTokenProviderHook(token)

    def respond(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"ok": True})

    return httpx.AsyncClient(
        transport=httpx.MockTransport(respond),
        event_hooks={"request": [set_authorization]},
    )


def test_from_client_accepts_http_client_with_request_hook_and_no_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    api = _ObservabilityAPI.from_client(_make_client(None, async_client=_service_account_client([])))
    assert api.api_key is None


def test_headers_omit_authorization_without_key() -> None:
    api = _ObservabilityAPI(base_url="https://api.test.ai", api_key=None, http_client=None)
    assert api._headers() == {"Content-Type": "application/json"}


@pytest.mark.asyncio
async def test_keyless_requests_carry_the_authorization_set_by_the_request_hook(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    seen: list[httpx.Request] = []
    api = _ObservabilityAPI.from_client(_make_client(None, async_client=_service_account_client(seen)))

    await api.get("/projects/p")
    await api.post("/projects", {"name": "p"})

    assert [request.headers["Authorization"] for request in seen] == ["Bearer sa-token", "Bearer sa-token"]
    assert all("None" not in request.headers["Authorization"] for request in seen)


@pytest.mark.asyncio
async def test_hook_authorization_replaces_the_client_key() -> None:
    seen: list[httpx.Request] = []
    api = _ObservabilityAPI.from_client(
        _make_client(_FakeSecurity("client-key"), async_client=_service_account_client(seen))
    )

    await api.get("/projects/p")

    assert seen[0].headers["Authorization"] == "Bearer sa-token"


def test_agents_control_plane_goes_through_the_hooked_client_without_a_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    async_client = _service_account_client([])
    control_plane = Mistral(api_key=None, async_client=async_client).evaluation._control_plane()
    assert control_plane.http_client is async_client
    assert control_plane.api_key is None
    assert control_plane.authenticates_requests


@pytest.mark.parametrize(
    ("server_url", "expected"),
    [
        ("https://api.mistral.ai", "https://console.mistral.ai"),
        ("https://api.eu.mistral.ai", "https://console.mistral.ai"),
        ("https://api.us.mistral.ai/", "https://console.mistral.ai"),
        ("https://api.acme.com", "https://console.acme.com"),
        ("https://api.mistralcdn.net:8443", "https://dashboard.mistralcdn.net:8443"),
        ("https://api.mistralcdn.net/", "https://dashboard.mistralcdn.net"),
        ("https://api.mistralcdn.network", "https://console.mistralcdn.network"),
        ("http://localhost:8000", None),
    ],
)
def test_console_base_url_derivation(server_url: str, expected: str | None) -> None:
    api = _ObservabilityAPI(base_url=server_url, api_key="test-key", http_client=None)
    assert api.console_base_url == expected


def test_console_base_url_override_wins_over_derivation() -> None:
    # A non-conforming server would derive nothing; the override is used instead.
    api = _ObservabilityAPI(
        base_url="https://eval.acme.internal",
        api_key="test-key",
        http_client=None,
        console_url="https://studio.acme.internal/",
    )
    # Trailing slash is trimmed; derivation is bypassed entirely.
    assert api.console_base_url == "https://studio.acme.internal"


def test_from_client_reads_console_url_from_client(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MISTRAL_API_KEY", "env-key")
    client = _make_client(None)
    client._console_url = "https://studio.acme.internal"  # type: ignore[attr-defined]
    api = _ObservabilityAPI.from_client(client)
    assert api.console_base_url == "https://studio.acme.internal"
