from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.disconnect_connected_server_confirm_live_sites import DisconnectConnectedServerConfirmLiveSites
from ...models.disconnect_connected_server_response_409 import DisconnectConnectedServerResponse409
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    server_id: UUID,
    *,
    confirm_live_sites: DisconnectConnectedServerConfirmLiveSites | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_confirm_live_sites: str | Unset = UNSET
    if not isinstance(confirm_live_sites, Unset):
        json_confirm_live_sites = confirm_live_sites.value

    params["confirm_live_sites"] = json_confirm_live_sites

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/compute/connected-servers/{server_id}".format(
            server_id=quote(str(server_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | DisconnectConnectedServerResponse409 | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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
        response_409 = DisconnectConnectedServerResponse409.from_dict(response.json())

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
) -> Response[Any | DisconnectConnectedServerResponse409 | Error]:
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
    confirm_live_sites: DisconnectConnectedServerConfirmLiveSites | Unset = UNSET,
) -> Response[Any | DisconnectConnectedServerResponse409 | Error]:
    """Disconnect a server; its monthly charge stops. Nothing on the machine is touched by us.

     The agent's next report receives `410` and removes its own files only. Needs
    `billing.payment.manage`. Audited `compute.connected_server.remove` (metadata `live_sites`).
    DAY-0917: while the machine still serves live sites the call is refused `409 live_sites_on_server` —
    `details[0]` is `{field: live_sites, code: count, message: "<N>"}` (the exact count), then up to 10
    `{field: domain, code: live_site, message: "<domain>"}` — until it is repeated with
    `confirm_live_sites=true`.

    Args:
        server_id (UUID):
        confirm_live_sites (DisconnectConnectedServerConfirmLiveSites | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | DisconnectConnectedServerResponse409 | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        confirm_live_sites=confirm_live_sites,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    confirm_live_sites: DisconnectConnectedServerConfirmLiveSites | Unset = UNSET,
) -> Any | DisconnectConnectedServerResponse409 | Error | None:
    """Disconnect a server; its monthly charge stops. Nothing on the machine is touched by us.

     The agent's next report receives `410` and removes its own files only. Needs
    `billing.payment.manage`. Audited `compute.connected_server.remove` (metadata `live_sites`).
    DAY-0917: while the machine still serves live sites the call is refused `409 live_sites_on_server` —
    `details[0]` is `{field: live_sites, code: count, message: "<N>"}` (the exact count), then up to 10
    `{field: domain, code: live_site, message: "<domain>"}` — until it is repeated with
    `confirm_live_sites=true`.

    Args:
        server_id (UUID):
        confirm_live_sites (DisconnectConnectedServerConfirmLiveSites | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | DisconnectConnectedServerResponse409 | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        confirm_live_sites=confirm_live_sites,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    confirm_live_sites: DisconnectConnectedServerConfirmLiveSites | Unset = UNSET,
) -> Response[Any | DisconnectConnectedServerResponse409 | Error]:
    """Disconnect a server; its monthly charge stops. Nothing on the machine is touched by us.

     The agent's next report receives `410` and removes its own files only. Needs
    `billing.payment.manage`. Audited `compute.connected_server.remove` (metadata `live_sites`).
    DAY-0917: while the machine still serves live sites the call is refused `409 live_sites_on_server` —
    `details[0]` is `{field: live_sites, code: count, message: "<N>"}` (the exact count), then up to 10
    `{field: domain, code: live_site, message: "<domain>"}` — until it is repeated with
    `confirm_live_sites=true`.

    Args:
        server_id (UUID):
        confirm_live_sites (DisconnectConnectedServerConfirmLiveSites | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | DisconnectConnectedServerResponse409 | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        confirm_live_sites=confirm_live_sites,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    confirm_live_sites: DisconnectConnectedServerConfirmLiveSites | Unset = UNSET,
) -> Any | DisconnectConnectedServerResponse409 | Error | None:
    """Disconnect a server; its monthly charge stops. Nothing on the machine is touched by us.

     The agent's next report receives `410` and removes its own files only. Needs
    `billing.payment.manage`. Audited `compute.connected_server.remove` (metadata `live_sites`).
    DAY-0917: while the machine still serves live sites the call is refused `409 live_sites_on_server` —
    `details[0]` is `{field: live_sites, code: count, message: "<N>"}` (the exact count), then up to 10
    `{field: domain, code: live_site, message: "<domain>"}` — until it is repeated with
    `confirm_live_sites=true`.

    Args:
        server_id (UUID):
        confirm_live_sites (DisconnectConnectedServerConfirmLiveSites | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | DisconnectConnectedServerResponse409 | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            confirm_live_sites=confirm_live_sites,
        )
    ).parsed
