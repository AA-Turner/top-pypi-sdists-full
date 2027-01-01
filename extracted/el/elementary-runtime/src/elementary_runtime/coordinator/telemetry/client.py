from collections.abc import Sequence
from contextlib import AsyncExitStack

import httpx
from pydantic import ValidationError

from elementary_runtime.coordinator.errors import TelemetryRequestError
from elementary_runtime.coordinator.http import (
    HttpConfig,
    get_headers,
    get_url,
    parse_error_body,
)
from elementary_runtime.protocol.http import Headers, Paths
from elementary_runtime.protocol.telemetry import (
    TelemetryEvent,
    TelemetryRequest,
    TelemetryResponse,
)

TELEMETRY_TIMEOUT = httpx.Timeout(
    connect=10.0,
    read=10.0,
    write=10.0,
    pool=10.0,
)


def _is_retryable_status(status_code: int) -> bool:
    return status_code == 429 or status_code >= 500


class TelemetryClient:
    def __init__(
        self,
        http_config: HttpConfig,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._http_config = http_config
        self._client = client

    async def send(self, events: Sequence[TelemetryEvent]) -> TelemetryResponse:
        body = TelemetryRequest(events=list(events)).model_dump(mode="json")
        url = get_url(self._http_config, Paths.TELEMETRY)
        headers = get_headers(self._http_config)
        async with AsyncExitStack() as stack:
            client = self._client
            if client is None:
                client = await stack.enter_async_context(
                    httpx.AsyncClient(timeout=TELEMETRY_TIMEOUT)
                )
            response = await client.post(
                url,
                json=body,
                headers=headers,
                timeout=TELEMETRY_TIMEOUT,
            )
        return _parse_send_response(response)


def _parse_send_response(response: httpx.Response) -> TelemetryResponse:
    retry_after = response.headers.get(Headers.RETRY_AFTER)
    if not response.is_success:
        error = parse_error_body(response.content)
        retryable = (
            error.retryable
            if error is not None
            else _is_retryable_status(response.status_code)
        )
        raise TelemetryRequestError(
            f"telemetry request failed with status {response.status_code}",
            status_code=response.status_code,
            retry_after=retry_after,
            code=error.code if error is not None else None,
            request_id=error.request_id if error is not None else None,
            retryable=retryable,
        )
    try:
        parsed = TelemetryResponse.model_validate(response.json())
    except (ValueError, ValidationError):
        raise TelemetryRequestError(
            f"telemetry request failed with status {response.status_code}",
            status_code=response.status_code,
            retry_after=retry_after,
            code=None,
            request_id=None,
            retryable=False,
        ) from None
    return parsed
