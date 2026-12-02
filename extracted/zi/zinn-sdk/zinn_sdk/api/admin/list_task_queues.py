from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.task_queue_page import TaskQueuePage
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/task-queues",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TaskQueuePage | None:
    if response.status_code == 200:
        response_200 = TaskQueuePage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TaskQueuePage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | TaskQueuePage]:
    """Live depth and worker count for every Temporal task queue.

     What each queue is for, how many workers are polling it, how deep its backlog is and how fast it is
    draining. Staff only plus `platform.observability.read`.

    **The row that matters is one with a backlog and zero pollers.** A workflow started onto a queue
    nobody serves does not error, does not show as failed in the Executions tab and fires no alert — it
    waits for ever while the feature it implements silently does not happen. That was #641 (`extras`,
    declared and never served). This endpoint is how that becomes visible in one glance.

    `backlog` is Temporal's approximate count of tasks **waiting**, not tasks already dispatched and
    running — so a queue with eight six-hour backups in flight and nothing queued behind them reports
    `0`, correctly. Read it beside `dispatch_rate` and the poller counts, which is why all three are
    returned.

    Read live from Temporal on each request rather than from a stored metric: a cached depth answers
    "was it stuck a minute ago", and the question is always "is it stuck now".

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaskQueuePage]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | TaskQueuePage | None:
    """Live depth and worker count for every Temporal task queue.

     What each queue is for, how many workers are polling it, how deep its backlog is and how fast it is
    draining. Staff only plus `platform.observability.read`.

    **The row that matters is one with a backlog and zero pollers.** A workflow started onto a queue
    nobody serves does not error, does not show as failed in the Executions tab and fires no alert — it
    waits for ever while the feature it implements silently does not happen. That was #641 (`extras`,
    declared and never served). This endpoint is how that becomes visible in one glance.

    `backlog` is Temporal's approximate count of tasks **waiting**, not tasks already dispatched and
    running — so a queue with eight six-hour backups in flight and nothing queued behind them reports
    `0`, correctly. Read it beside `dispatch_rate` and the poller counts, which is why all three are
    returned.

    Read live from Temporal on each request rather than from a stored metric: a cached depth answers
    "was it stuck a minute ago", and the question is always "is it stuck now".

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaskQueuePage
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | TaskQueuePage]:
    """Live depth and worker count for every Temporal task queue.

     What each queue is for, how many workers are polling it, how deep its backlog is and how fast it is
    draining. Staff only plus `platform.observability.read`.

    **The row that matters is one with a backlog and zero pollers.** A workflow started onto a queue
    nobody serves does not error, does not show as failed in the Executions tab and fires no alert — it
    waits for ever while the feature it implements silently does not happen. That was #641 (`extras`,
    declared and never served). This endpoint is how that becomes visible in one glance.

    `backlog` is Temporal's approximate count of tasks **waiting**, not tasks already dispatched and
    running — so a queue with eight six-hour backups in flight and nothing queued behind them reports
    `0`, correctly. Read it beside `dispatch_rate` and the poller counts, which is why all three are
    returned.

    Read live from Temporal on each request rather than from a stored metric: a cached depth answers
    "was it stuck a minute ago", and the question is always "is it stuck now".

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaskQueuePage]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | TaskQueuePage | None:
    """Live depth and worker count for every Temporal task queue.

     What each queue is for, how many workers are polling it, how deep its backlog is and how fast it is
    draining. Staff only plus `platform.observability.read`.

    **The row that matters is one with a backlog and zero pollers.** A workflow started onto a queue
    nobody serves does not error, does not show as failed in the Executions tab and fires no alert — it
    waits for ever while the feature it implements silently does not happen. That was #641 (`extras`,
    declared and never served). This endpoint is how that becomes visible in one glance.

    `backlog` is Temporal's approximate count of tasks **waiting**, not tasks already dispatched and
    running — so a queue with eight six-hour backups in flight and nothing queued behind them reports
    `0`, correctly. Read it beside `dispatch_rate` and the poller counts, which is why all three are
    returned.

    Read live from Temporal on each request rather than from a stored metric: a cached depth answers
    "was it stuck a minute ago", and the question is always "is it stuck now".

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaskQueuePage
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
