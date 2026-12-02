from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_refusal import ConnectRefusal
from ...models.connected_server_panel_state import ConnectedServerPanelState
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/compute/connected-servers/{server_id}/panel".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectRefusal | ConnectedServerPanelState | Error | None:
    if response.status_code == 200:
        response_200 = ConnectedServerPanelState.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = ConnectedServerPanelState.from_dict(response.json())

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
) -> Response[ConnectRefusal | ConnectedServerPanelState | Error]:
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
) -> Response[ConnectRefusal | ConnectedServerPanelState | Error]:
    """Remove the panel and our access to the machine.

     An unspent line simply dies (200, `panel_state` empty). If our access may be on the machine, the row
    goes to `revoking` (202): the machine's agent removes our account, both key files and the sudo entry
    on its next report, then our stored login is deleted. Idempotent. A build that may still be running
    is refused. Audit-logged.

    Args:
        server_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | ConnectedServerPanelState | Error]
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
) -> ConnectRefusal | ConnectedServerPanelState | Error | None:
    """Remove the panel and our access to the machine.

     An unspent line simply dies (200, `panel_state` empty). If our access may be on the machine, the row
    goes to `revoking` (202): the machine's agent removes our account, both key files and the sudo entry
    on its next report, then our stored login is deleted. Idempotent. A build that may still be running
    is refused. Audit-logged.

    Args:
        server_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | ConnectedServerPanelState | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ConnectRefusal | ConnectedServerPanelState | Error]:
    """Remove the panel and our access to the machine.

     An unspent line simply dies (200, `panel_state` empty). If our access may be on the machine, the row
    goes to `revoking` (202): the machine's agent removes our account, both key files and the sudo entry
    on its next report, then our stored login is deleted. Idempotent. A build that may still be running
    is refused. Audit-logged.

    Args:
        server_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | ConnectedServerPanelState | Error]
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
) -> ConnectRefusal | ConnectedServerPanelState | Error | None:
    """Remove the panel and our access to the machine.

     An unspent line simply dies (200, `panel_state` empty). If our access may be on the machine, the row
    goes to `revoking` (202): the machine's agent removes our account, both key files and the sudo entry
    on its next report, then our stored login is deleted. Idempotent. A build that may still be running
    is refused. Audit-logged.

    Args:
        server_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | ConnectedServerPanelState | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
