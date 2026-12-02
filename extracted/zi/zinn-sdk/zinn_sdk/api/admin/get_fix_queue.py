from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_fix_queue_response_200 import GetFixQueueResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ops/fix-queue",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetFixQueueResponse200 | None:
    if response.status_code == 200:
        response_200 = GetFixQueueResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetFixQueueResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetFixQueueResponse200]:
    """Every open defect cluster of the fix queue, and the day's open/closed counts.

     docs/1001 §6a. One open row per defect cluster (the log signature): proposed, recurred,
    claimed or needs_owner. A cluster unseen for 7 days closes as stale; a known fix
    closes it as fixed and its return reopens it as recurred. The morning log review
    leads with the same counts. No cap: the list is the work. Staff only
    (`ops.deploys.read`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetFixQueueResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetFixQueueResponse200 | None:
    """Every open defect cluster of the fix queue, and the day's open/closed counts.

     docs/1001 §6a. One open row per defect cluster (the log signature): proposed, recurred,
    claimed or needs_owner. A cluster unseen for 7 days closes as stale; a known fix
    closes it as fixed and its return reopens it as recurred. The morning log review
    leads with the same counts. No cap: the list is the work. Staff only
    (`ops.deploys.read`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetFixQueueResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetFixQueueResponse200]:
    """Every open defect cluster of the fix queue, and the day's open/closed counts.

     docs/1001 §6a. One open row per defect cluster (the log signature): proposed, recurred,
    claimed or needs_owner. A cluster unseen for 7 days closes as stale; a known fix
    closes it as fixed and its return reopens it as recurred. The morning log review
    leads with the same counts. No cap: the list is the work. Staff only
    (`ops.deploys.read`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetFixQueueResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetFixQueueResponse200 | None:
    """Every open defect cluster of the fix queue, and the day's open/closed counts.

     docs/1001 §6a. One open row per defect cluster (the log signature): proposed, recurred,
    claimed or needs_owner. A cluster unseen for 7 days closes as stale; a known fix
    closes it as fixed and its return reopens it as recurred. The morning log review
    leads with the same counts. No cap: the list is the work. Staff only
    (`ops.deploys.read`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetFixQueueResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
