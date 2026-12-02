from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.board_inbound_endpoint_with_secret import BoardInboundEndpointWithSecret
from ...models.board_inbound_endpoint_write import BoardInboundEndpointWrite
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    board_id: UUID,
    *,
    body: BoardInboundEndpointWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency/boards/{board_id}/inbound-endpoints".format(
            board_id=quote(str(board_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BoardInboundEndpointWithSecret | Error | None:
    if response.status_code == 201:
        response_201 = BoardInboundEndpointWithSecret.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BoardInboundEndpointWithSecret | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BoardInboundEndpointWrite,
) -> Response[BoardInboundEndpointWithSecret | Error]:
    """Create an inbound endpoint.

     Returns the full URL to paste into the sending system, and the secret **once**.

    The URL carries one opaque key, not the board id — so it leaks no internal identifier into somebody
    else's logs, and rotating the secret does not change the URL. Tenancy comes off the endpoint row and
    never out of the POSTed body, which is what makes it unforgeable across tenants.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardInboundEndpointWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardInboundEndpointWithSecret | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BoardInboundEndpointWrite,
) -> BoardInboundEndpointWithSecret | Error | None:
    """Create an inbound endpoint.

     Returns the full URL to paste into the sending system, and the secret **once**.

    The URL carries one opaque key, not the board id — so it leaks no internal identifier into somebody
    else's logs, and rotating the secret does not change the URL. Tenancy comes off the endpoint row and
    never out of the POSTed body, which is what makes it unforgeable across tenants.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardInboundEndpointWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardInboundEndpointWithSecret | Error
    """

    return sync_detailed(
        board_id=board_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BoardInboundEndpointWrite,
) -> Response[BoardInboundEndpointWithSecret | Error]:
    """Create an inbound endpoint.

     Returns the full URL to paste into the sending system, and the secret **once**.

    The URL carries one opaque key, not the board id — so it leaks no internal identifier into somebody
    else's logs, and rotating the secret does not change the URL. Tenancy comes off the endpoint row and
    never out of the POSTed body, which is what makes it unforgeable across tenants.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardInboundEndpointWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardInboundEndpointWithSecret | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BoardInboundEndpointWrite,
) -> BoardInboundEndpointWithSecret | Error | None:
    """Create an inbound endpoint.

     Returns the full URL to paste into the sending system, and the secret **once**.

    The URL carries one opaque key, not the board id — so it leaks no internal identifier into somebody
    else's logs, and rotating the secret does not change the URL. Tenancy comes off the endpoint row and
    never out of the POSTed body, which is what makes it unforgeable across tenants.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BoardInboundEndpointWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardInboundEndpointWithSecret | Error
    """

    return (
        await asyncio_detailed(
            board_id=board_id,
            client=client,
            body=body,
        )
    ).parsed
