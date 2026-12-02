from unittest.mock import AsyncMock, patch

import httpx
import pytest

from mistralai.evaluations._api import (
    ObservabilityAPIError,
    ObservabilityUnknownOutcomeError,
    _ObservabilityAPI,
)


def _make_api() -> _ObservabilityAPI:
    return _ObservabilityAPI(base_url="https://api.test.ai", api_key="test-key", http_client=None)


def _make_response(status_code: int, json_body: dict | None = None) -> httpx.Response:
    return httpx.Response(
        status_code=status_code,
        json=json_body or {},
        request=httpx.Request("POST", "https://api.test.ai/test"),
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [500, 502, 503, 504])
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_post_server_error_is_unknown_outcome_without_retry(mock_sleep: AsyncMock, status_code: int) -> None:
    api = _make_api()
    client = AsyncMock()
    client.request = AsyncMock(return_value=_make_response(status_code))

    with pytest.raises(ObservabilityUnknownOutcomeError) as exc_info:
        await api._post(client, "/runs", {"name": "t"}, retry_on_server_error=False)

    assert exc_info.value.status_code == status_code
    assert str(exc_info.value) == (
        f"API request failed with status {status_code}; the request may or may not have been applied"
    )
    client.request.assert_called_once()
    mock_sleep.assert_not_called()


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_post_retries_on_429(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    client = AsyncMock()
    client.request = AsyncMock(side_effect=[_make_response(429), _make_response(201, {"id": "r"})])

    status, data = await api._post(client, "/runs", {"name": "t"})

    assert (status, data) == (201, {"id": "r"})
    assert client.request.call_count == 2


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_post_429_exhausted_is_plain_api_error(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    client = AsyncMock()
    client.request = AsyncMock(return_value=_make_response(429))

    with pytest.raises(ObservabilityAPIError) as exc_info:
        await api._post(client, "/runs", {"name": "t"})

    assert not isinstance(exc_info.value, ObservabilityUnknownOutcomeError)
    assert exc_info.value.status_code == 429
    assert client.request.call_count == 4


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_get_still_retries_on_503(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    client = AsyncMock()
    client.request = AsyncMock(side_effect=[_make_response(503), _make_response(200, {"ok": True})])

    assert await api._get(client, "/x") == {"ok": True}
    assert client.request.call_count == 2


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_patch_still_retries_on_503(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    client = AsyncMock()
    client.request = AsyncMock(side_effect=[_make_response(503), _make_response(200, {"ok": True})])

    assert await api._patch(client, "/x", {}) == {"ok": True}
    assert client.request.call_count == 2


@pytest.mark.asyncio
async def test_409_exposes_status_and_error_code() -> None:
    api = _make_api()
    body = {
        "detail": {"message": "conflict", "error_code": "EVALUATION_RUN_OUTPUT_RECORD_CONFLICT"},
        "raw_error": {},
    }
    client = AsyncMock()
    client.request = AsyncMock(return_value=_make_response(409, body))

    with pytest.raises(ObservabilityAPIError) as exc_info:
        await api._post(client, "/runs", {"name": "t"})

    assert not isinstance(exc_info.value, ObservabilityUnknownOutcomeError)
    assert exc_info.value.status_code == 409
    assert exc_info.value.error_code == "EVALUATION_RUN_OUTPUT_RECORD_CONFLICT"
    client.request.assert_called_once()


@pytest.mark.asyncio
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_post_keeps_retrying_server_errors_by_default(mock_sleep: AsyncMock) -> None:
    api = _make_api()
    client = AsyncMock()
    client.request = AsyncMock(side_effect=[_make_response(504), _make_response(200, {"ok": True})])

    assert await api._post(client, "/statistics/recompute", {}) == (200, {"ok": True})
    assert client.request.call_count == 2


@pytest.mark.asyncio
async def test_upload_endpoints_opt_out_of_server_error_retries() -> None:
    from mistralai.evaluations._endpoints import _ObservabilityEndpoints
    from mistralai.evaluations.api_models import BulkCreateOutputRecordsRequest

    api = AsyncMock()
    api.post = AsyncMock(return_value={"created_count": 0})
    endpoints = _ObservabilityEndpoints(api)
    await endpoints.upload_output_records("run-1", BulkCreateOutputRecordsRequest(records=[]))
    assert api.post.call_args.kwargs == {"retry_on_server_error": False}
