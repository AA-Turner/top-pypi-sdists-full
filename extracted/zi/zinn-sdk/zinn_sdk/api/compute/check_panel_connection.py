from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.panel_connection import PanelConnection
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/panels/connections/{connection_id}/check".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PanelConnection | None:
    if response.status_code == 200:
        response_200 = PanelConnection.from_dict(response.json())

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
) -> Response[Error | PanelConnection]:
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
) -> Response[Error | PanelConnection]:
    """Re-probe what this panel can actually do.

     ⛔⛔ **Rewrites `provedCapabilities` from what the panel DEMONSTRATED**, never from what the adapter
    can express. A Plesk box can answer every read perfectly and refuse `/cli/*/call` outright, because
    the command-line gateway is separately licensed and separately permissioned — and both one-click
    login and licence installation go through it. Re-probing matters because the answer changes without
    telling us: the customer's own administrator can restrict it, or the licence can lapse.

    ⛔ A failed check CLEARS `provedCapabilities` rather than keeping yesterday's list, so the screen
    stops offering buttons against a panel we can no longer reach. Requires `connections.manage`.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PanelConnection]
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
) -> Error | PanelConnection | None:
    """Re-probe what this panel can actually do.

     ⛔⛔ **Rewrites `provedCapabilities` from what the panel DEMONSTRATED**, never from what the adapter
    can express. A Plesk box can answer every read perfectly and refuse `/cli/*/call` outright, because
    the command-line gateway is separately licensed and separately permissioned — and both one-click
    login and licence installation go through it. Re-probing matters because the answer changes without
    telling us: the customer's own administrator can restrict it, or the licence can lapse.

    ⛔ A failed check CLEARS `provedCapabilities` rather than keeping yesterday's list, so the screen
    stops offering buttons against a panel we can no longer reach. Requires `connections.manage`.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PanelConnection
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PanelConnection]:
    """Re-probe what this panel can actually do.

     ⛔⛔ **Rewrites `provedCapabilities` from what the panel DEMONSTRATED**, never from what the adapter
    can express. A Plesk box can answer every read perfectly and refuse `/cli/*/call` outright, because
    the command-line gateway is separately licensed and separately permissioned — and both one-click
    login and licence installation go through it. Re-probing matters because the answer changes without
    telling us: the customer's own administrator can restrict it, or the licence can lapse.

    ⛔ A failed check CLEARS `provedCapabilities` rather than keeping yesterday's list, so the screen
    stops offering buttons against a panel we can no longer reach. Requires `connections.manage`.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PanelConnection]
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
) -> Error | PanelConnection | None:
    """Re-probe what this panel can actually do.

     ⛔⛔ **Rewrites `provedCapabilities` from what the panel DEMONSTRATED**, never from what the adapter
    can express. A Plesk box can answer every read perfectly and refuse `/cli/*/call` outright, because
    the command-line gateway is separately licensed and separately permissioned — and both one-click
    login and licence installation go through it. Re-probing matters because the answer changes without
    telling us: the customer's own administrator can restrict it, or the licence can lapse.

    ⛔ A failed check CLEARS `provedCapabilities` rather than keeping yesterday's list, so the screen
    stops offering buttons against a panel we can no longer reach. Requires `connections.manage`.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PanelConnection
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
