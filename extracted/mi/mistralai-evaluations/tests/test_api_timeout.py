from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from mistralai.evaluations._api import _REQUEST_TIMEOUT_SECONDS, _ObservabilityAPI, _request_timeout_for


def _make_api(http_client: httpx.AsyncClient | None = None) -> _ObservabilityAPI:
    return _ObservabilityAPI(base_url="https://api.test.ai", api_key="test-key", http_client=http_client)


def _ok_response() -> httpx.Response:
    return httpx.Response(200, json={"ok": True}, request=httpx.Request("GET", "https://api.test.ai/test"))


def test_timeout_constant_is_a_float() -> None:
    assert _REQUEST_TIMEOUT_SECONDS == 60.0
    assert isinstance(_REQUEST_TIMEOUT_SECONDS, float)


@pytest.mark.parametrize(
    ("timeout_ms", "expected"),
    [(None, 60.0), (0, 60.0), (5_000, 60.0), (120_000, 120.0)],
)
def test_request_timeout_takes_the_longer_of_default_and_client(timeout_ms: int | None, expected: float) -> None:
    client = SimpleNamespace(sdk_configuration=SimpleNamespace(timeout_ms=timeout_ms))
    assert _request_timeout_for(client) == expected


@pytest.mark.asyncio
async def test_custom_request_timeout_is_sent() -> None:
    api = _ObservabilityAPI(base_url="https://api.test.ai", api_key="test-key", http_client=None, request_timeout=120.0)
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=_ok_response())

    await api._post(mock_client, "/b", {"x": 1})

    assert mock_client.request.call_args.kwargs["timeout"] == 120.0


@pytest.mark.asyncio
async def test_all_methods_send_timeout() -> None:
    api = _make_api()
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=_ok_response())

    await api._get(mock_client, "/a")
    await api._post(mock_client, "/b", {"x": 1})
    await api._patch(mock_client, "/c", {"x": 1})

    assert mock_client.request.call_count == 3
    for call in mock_client.request.call_args_list:
        assert call.kwargs["timeout"] == 60.0


@pytest.mark.asyncio
async def test_no_shared_client_path_sends_timeout() -> None:
    api = _make_api(http_client=None)
    created = AsyncMock()
    created.request = AsyncMock(return_value=_ok_response())
    created.__aenter__ = AsyncMock(return_value=created)
    created.__aexit__ = AsyncMock(return_value=None)

    with patch("mistralai.evaluations._http.new_async_client", return_value=created):
        await api.get("/a")
        await api.post("/b", {"x": 1})
        await api.patch("/c", {"x": 1})

    assert created.request.call_count == 3
    for call in created.request.call_args_list:
        assert call.kwargs["timeout"] == 60.0


@pytest.mark.asyncio
async def test_real_client_per_request_timeout_leaves_client_untouched() -> None:
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.extensions["timeout"]))
        return httpx.Response(200, json={"ok": True})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler), timeout=5.0) as client:
        api = _make_api(client)
        await api.get("/a")
        await api.post("/b", {"x": 1})
        await api.patch("/c", {"x": 1})
        assert client.timeout == httpx.Timeout(5.0)

    assert len(seen) == 3
    for timeouts in seen:
        assert timeouts == {"connect": 60.0, "read": 60.0, "write": 60.0, "pool": 60.0}


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_timeout_retried_for_get_not_for_post(mock_sleep: AsyncMock) -> None:
    api = _make_api()

    get_client = AsyncMock()
    get_client.request = AsyncMock(side_effect=[httpx.ReadTimeout("slow"), _ok_response()])
    assert await api._get(get_client, "/a") == {"ok": True}
    assert get_client.request.call_count == 2

    post_client = AsyncMock()
    post_client.request = AsyncMock(side_effect=httpx.ReadTimeout("slow"))
    with pytest.raises(httpx.ReadTimeout):
        await api._post(post_client, "/b", {"x": 1})
    assert post_client.request.call_count == 1
