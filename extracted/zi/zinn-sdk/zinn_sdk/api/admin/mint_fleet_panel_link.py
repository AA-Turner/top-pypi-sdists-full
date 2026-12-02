from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.fleet_panel_kind import FleetPanelKind
from ...models.fleet_panel_link import FleetPanelLink
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    panel: FleetPanelKind,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/fleet/servers/{server_id}/panels/{panel}/link".format(
            server_id=quote(str(server_id), safe=""),
            panel=quote(str(panel), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | FleetPanelLink | None:
    if response.status_code == 200:
        response_200 = FleetPanelLink.from_dict(response.json())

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
) -> Response[Error | FleetPanelLink]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    panel: FleetPanelKind,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | FleetPanelLink]:
    """Mint a short-lived link into a server ops panel (staff, audit-logged).

     Minted on click rather than published in the server list, so opening WebAdmin or phpMyAdmin on a box
    leaves an audit line naming the operator. The URL is the Cloudflare-Access-gated panel address the
    host reported: Access is the outer identity door and the panel's own login the inner one, and a non-
    HTTPS address is never returned. A panel with no fresh report is a `404`. The caller must also pass
    the platform panel-access policy. Requires staff + `fleet.exec`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        panel (FleetPanelKind): The ops panels a fleet host exposes behind Cloudflare Access.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetPanelLink]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        panel=panel,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    panel: FleetPanelKind,
    *,
    client: AuthenticatedClient | Client,
) -> Error | FleetPanelLink | None:
    """Mint a short-lived link into a server ops panel (staff, audit-logged).

     Minted on click rather than published in the server list, so opening WebAdmin or phpMyAdmin on a box
    leaves an audit line naming the operator. The URL is the Cloudflare-Access-gated panel address the
    host reported: Access is the outer identity door and the panel's own login the inner one, and a non-
    HTTPS address is never returned. A panel with no fresh report is a `404`. The caller must also pass
    the platform panel-access policy. Requires staff + `fleet.exec`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        panel (FleetPanelKind): The ops panels a fleet host exposes behind Cloudflare Access.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetPanelLink
    """

    return sync_detailed(
        server_id=server_id,
        panel=panel,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    panel: FleetPanelKind,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | FleetPanelLink]:
    """Mint a short-lived link into a server ops panel (staff, audit-logged).

     Minted on click rather than published in the server list, so opening WebAdmin or phpMyAdmin on a box
    leaves an audit line naming the operator. The URL is the Cloudflare-Access-gated panel address the
    host reported: Access is the outer identity door and the panel's own login the inner one, and a non-
    HTTPS address is never returned. A panel with no fresh report is a `404`. The caller must also pass
    the platform panel-access policy. Requires staff + `fleet.exec`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        panel (FleetPanelKind): The ops panels a fleet host exposes behind Cloudflare Access.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetPanelLink]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        panel=panel,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    panel: FleetPanelKind,
    *,
    client: AuthenticatedClient | Client,
) -> Error | FleetPanelLink | None:
    """Mint a short-lived link into a server ops panel (staff, audit-logged).

     Minted on click rather than published in the server list, so opening WebAdmin or phpMyAdmin on a box
    leaves an audit line naming the operator. The URL is the Cloudflare-Access-gated panel address the
    host reported: Access is the outer identity door and the panel's own login the inner one, and a non-
    HTTPS address is never returned. A panel with no fresh report is a `404`. The caller must also pass
    the platform panel-access policy. Requires staff + `fleet.exec`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        panel (FleetPanelKind): The ops panels a fleet host exposes behind Cloudflare Access.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetPanelLink
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            panel=panel,
            client=client,
        )
    ).parsed
