from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/reviews".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """The account's scheduled reviews, and what a new one can cover (AUTOREVIEW1).

     Gated on `ads.view`. Every scheduled review of the connection (latest due first, at most 300): what
    it judges, its due day, its status (`scheduled`, `due`, `decided`, `cancelled`) and, once due, the
    measured verdict and the recommended decision. `campaigns` are the campaigns with stored figures in
    the last 30 days and `changes` the changes applied in the last 30 days, which a new review can
    cover. Read from our own rows — never a network call; the verdict is written by the review's own
    Temporal workflow on its due day (docs/1006 §54).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """The account's scheduled reviews, and what a new one can cover (AUTOREVIEW1).

     Gated on `ads.view`. Every scheduled review of the connection (latest due first, at most 300): what
    it judges, its due day, its status (`scheduled`, `due`, `decided`, `cancelled`) and, once due, the
    measured verdict and the recommended decision. `campaigns` are the campaigns with stored figures in
    the last 30 days and `changes` the changes applied in the last 30 days, which a new review can
    cover. Read from our own rows — never a network call; the verdict is written by the review's own
    Temporal workflow on its due day (docs/1006 §54).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """The account's scheduled reviews, and what a new one can cover (AUTOREVIEW1).

     Gated on `ads.view`. Every scheduled review of the connection (latest due first, at most 300): what
    it judges, its due day, its status (`scheduled`, `due`, `decided`, `cancelled`) and, once due, the
    measured verdict and the recommended decision. `campaigns` are the campaigns with stored figures in
    the last 30 days and `changes` the changes applied in the last 30 days, which a new review can
    cover. Read from our own rows — never a network call; the verdict is written by the review's own
    Temporal workflow on its due day (docs/1006 §54).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """The account's scheduled reviews, and what a new one can cover (AUTOREVIEW1).

     Gated on `ads.view`. Every scheduled review of the connection (latest due first, at most 300): what
    it judges, its due day, its status (`scheduled`, `due`, `decided`, `cancelled`) and, once due, the
    measured verdict and the recommended decision. `campaigns` are the campaigns with stored figures in
    the last 30 days and `changes` the changes applied in the last 30 days, which a new review can
    cover. Read from our own rows — never a network call; the verdict is written by the review's own
    Temporal workflow on its due day (docs/1006 §54).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
