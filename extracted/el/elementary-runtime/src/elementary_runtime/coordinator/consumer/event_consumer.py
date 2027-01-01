from collections.abc import AsyncGenerator
from contextlib import AsyncExitStack

import httpx

from elementary_runtime.coordinator.consumer.event_reader import (
    EventReader,
    StreamParseFailure,
)
from elementary_runtime.coordinator.errors import ApiTransportError, StreamRequestError
from elementary_runtime.coordinator.http import (
    HttpConfig,
    get_headers,
    get_url,
    parse_error_body,
)
from elementary_runtime.protocol.http import Headers, Paths
from elementary_runtime.protocol.tasks.stream import StreamEvent, StreamTasksQuery

SSE_ACCEPT = "text/event-stream"
STREAM_TIMEOUT = httpx.Timeout(
    connect=10.0,
    read=None,
    write=10.0,
    pool=10.0,
)


async def _raise_for_stream_status(response: httpx.Response) -> None:
    if response.is_success:
        return
    retry_after = response.headers.get(Headers.RETRY_AFTER)
    await response.aread()
    error = parse_error_body(response.content)
    raise StreamRequestError(
        f"stream request failed with status {response.status_code}",
        status_code=response.status_code,
        retry_after=retry_after,
        code=error.code if error is not None else None,
        request_id=error.request_id if error is not None else None,
        retryable=error.retryable if error is not None else False,
    )


class TaskEventsConsumer:
    def __init__(
        self,
        http_config: HttpConfig,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._http_config = http_config
        self._client = client

    async def consume(
        self, available_slots: int
    ) -> AsyncGenerator[StreamEvent | StreamParseFailure, None]:
        params = StreamTasksQuery(available_slots=available_slots).to_params()
        url = get_url(self._http_config, Paths.STREAM_TASKS)
        headers = get_headers(self._http_config)
        headers["Accept"] = SSE_ACCEPT
        reader = EventReader()
        try:
            async with AsyncExitStack() as stack:
                client = self._client
                if client is None:
                    client = await stack.enter_async_context(
                        httpx.AsyncClient(timeout=STREAM_TIMEOUT)
                    )
                async with client.stream(
                    "GET",
                    url,
                    params=params,
                    headers=headers,
                    timeout=STREAM_TIMEOUT,
                ) as response:
                    await _raise_for_stream_status(response)
                    async for event in reader.async_read_lines(response.aiter_lines()):
                        yield event
        except httpx.TransportError:
            raise ApiTransportError() from None
