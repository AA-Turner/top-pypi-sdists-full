from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_refusal import ConnectRefusal
from ...models.error import Error
from ...models.retry_connected_server_whole_move_account_response_202 import (
    RetryConnectedServerWholeMoveAccountResponse202,
)
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    account_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/connected-servers/{server_id}/panel-move/whole-server/accounts/{account_id}/retry".format(
            server_id=quote(str(server_id), safe=""),
            account_id=quote(str(account_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectRefusal | Error | RetryConnectedServerWholeMoveAccountResponse202 | None:
    if response.status_code == 202:
        response_202 = RetryConnectedServerWholeMoveAccountResponse202.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = ConnectRefusal.from_dict(response.json())

        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ConnectRefusal | Error | RetryConnectedServerWholeMoveAccountResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    account_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ConnectRefusal | Error | RetryConnectedServerWholeMoveAccountResponse202]:
    """Try a HELD account of a whole-server move again (P092).

     Only a held account; the move resumes if it had finished. Needs `sites.create`. Audited
    `compute.panel_server_move.account_retried` (metadata `move_id`, `username`). `409` code:
    `panel_move_account_not_held`.

    Args:
        server_id (UUID):
        account_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | Error | RetryConnectedServerWholeMoveAccountResponse202]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        account_id=account_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    account_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ConnectRefusal | Error | RetryConnectedServerWholeMoveAccountResponse202 | None:
    """Try a HELD account of a whole-server move again (P092).

     Only a held account; the move resumes if it had finished. Needs `sites.create`. Audited
    `compute.panel_server_move.account_retried` (metadata `move_id`, `username`). `409` code:
    `panel_move_account_not_held`.

    Args:
        server_id (UUID):
        account_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | Error | RetryConnectedServerWholeMoveAccountResponse202
    """

    return sync_detailed(
        server_id=server_id,
        account_id=account_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    account_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ConnectRefusal | Error | RetryConnectedServerWholeMoveAccountResponse202]:
    """Try a HELD account of a whole-server move again (P092).

     Only a held account; the move resumes if it had finished. Needs `sites.create`. Audited
    `compute.panel_server_move.account_retried` (metadata `move_id`, `username`). `409` code:
    `panel_move_account_not_held`.

    Args:
        server_id (UUID):
        account_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | Error | RetryConnectedServerWholeMoveAccountResponse202]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        account_id=account_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    account_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ConnectRefusal | Error | RetryConnectedServerWholeMoveAccountResponse202 | None:
    """Try a HELD account of a whole-server move again (P092).

     Only a held account; the move resumes if it had finished. Needs `sites.create`. Audited
    `compute.panel_server_move.account_retried` (metadata `move_id`, `username`). `409` code:
    `panel_move_account_not_held`.

    Args:
        server_id (UUID):
        account_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | Error | RetryConnectedServerWholeMoveAccountResponse202
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            account_id=account_id,
            client=client,
        )
    ).parsed
