from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_connected_server_whole_move_response_200 import GetConnectedServerWholeMoveResponse200
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/connected-servers/{server_id}/panel-move/whole-server".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetConnectedServerWholeMoveResponse200 | None:
    if response.status_code == 200:
        response_200 = GetConnectedServerWholeMoveResponse200.from_dict(response.json())

        return response_200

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetConnectedServerWholeMoveResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetConnectedServerWholeMoveResponse200]:
    """The latest whole-server move off a cPanel or Plesk server, with per-account progress (P092).

     `data` is null when no whole-server move was ever started for this server. Each account reads
    `pending`, `moving`, `done` or `held`; a held account names its `failure_class` and can be retried.
    Needs `sites.view`.

    Args:
        server_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetConnectedServerWholeMoveResponse200]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetConnectedServerWholeMoveResponse200 | None:
    """The latest whole-server move off a cPanel or Plesk server, with per-account progress (P092).

     `data` is null when no whole-server move was ever started for this server. Each account reads
    `pending`, `moving`, `done` or `held`; a held account names its `failure_class` and can be retried.
    Needs `sites.view`.

    Args:
        server_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetConnectedServerWholeMoveResponse200
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetConnectedServerWholeMoveResponse200]:
    """The latest whole-server move off a cPanel or Plesk server, with per-account progress (P092).

     `data` is null when no whole-server move was ever started for this server. Each account reads
    `pending`, `moving`, `done` or `held`; a held account names its `failure_class` and can be retried.
    Needs `sites.view`.

    Args:
        server_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetConnectedServerWholeMoveResponse200]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetConnectedServerWholeMoveResponse200 | None:
    """The latest whole-server move off a cPanel or Plesk server, with per-account progress (P092).

     `data` is null when no whole-server move was ever started for this server. Each account reads
    `pending`, `moving`, `done` or `held`; a held account names its `failure_class` and can be retried.
    Needs `sites.view`.

    Args:
        server_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetConnectedServerWholeMoveResponse200
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
