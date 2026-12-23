from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_refusal import ConnectRefusal
from ...models.error import Error
from ...models.request_connected_server_panel_move_body import RequestConnectedServerPanelMoveBody
from ...models.request_connected_server_panel_move_response_202 import RequestConnectedServerPanelMoveResponse202
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: RequestConnectedServerPanelMoveBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/connected-servers/{server_id}/panel-move".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectRefusal | Error | RequestConnectedServerPanelMoveResponse202 | None:
    if response.status_code == 202:
        response_202 = RequestConnectedServerPanelMoveResponse202.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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
) -> Response[ConnectRefusal | Error | RequestConnectedServerPanelMoveResponse202]:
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
    body: RequestConnectedServerPanelMoveBody,
) -> Response[ConnectRefusal | Error | RequestConnectedServerPanelMoveResponse202]:
    """Ask for the FREE move to the Zinn® panel.

     Only with `confirm=true`. Nothing on the machine or the other panel is touched: the discovered sites
    are added to the dashboard (a domain that cannot be added is skipped and named) and a support ticket
    for the migration is opened in the background, once per server. Needs `sites.create`. Audited
    `compute.connected_server.panel_move_requested` (metadata `imported`, `skipped`). `409` codes:
    `move_confirm_required`, `no_offer`, `not_connected`.

    Args:
        server_id (UUID):
        body (RequestConnectedServerPanelMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | Error | RequestConnectedServerPanelMoveResponse202]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RequestConnectedServerPanelMoveBody,
) -> ConnectRefusal | Error | RequestConnectedServerPanelMoveResponse202 | None:
    """Ask for the FREE move to the Zinn® panel.

     Only with `confirm=true`. Nothing on the machine or the other panel is touched: the discovered sites
    are added to the dashboard (a domain that cannot be added is skipped and named) and a support ticket
    for the migration is opened in the background, once per server. Needs `sites.create`. Audited
    `compute.connected_server.panel_move_requested` (metadata `imported`, `skipped`). `409` codes:
    `move_confirm_required`, `no_offer`, `not_connected`.

    Args:
        server_id (UUID):
        body (RequestConnectedServerPanelMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | Error | RequestConnectedServerPanelMoveResponse202
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RequestConnectedServerPanelMoveBody,
) -> Response[ConnectRefusal | Error | RequestConnectedServerPanelMoveResponse202]:
    """Ask for the FREE move to the Zinn® panel.

     Only with `confirm=true`. Nothing on the machine or the other panel is touched: the discovered sites
    are added to the dashboard (a domain that cannot be added is skipped and named) and a support ticket
    for the migration is opened in the background, once per server. Needs `sites.create`. Audited
    `compute.connected_server.panel_move_requested` (metadata `imported`, `skipped`). `409` codes:
    `move_confirm_required`, `no_offer`, `not_connected`.

    Args:
        server_id (UUID):
        body (RequestConnectedServerPanelMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | Error | RequestConnectedServerPanelMoveResponse202]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RequestConnectedServerPanelMoveBody,
) -> ConnectRefusal | Error | RequestConnectedServerPanelMoveResponse202 | None:
    """Ask for the FREE move to the Zinn® panel.

     Only with `confirm=true`. Nothing on the machine or the other panel is touched: the discovered sites
    are added to the dashboard (a domain that cannot be added is skipped and named) and a support ticket
    for the migration is opened in the background, once per server. Needs `sites.create`. Audited
    `compute.connected_server.panel_move_requested` (metadata `imported`, `skipped`). `409` codes:
    `move_confirm_required`, `no_offer`, `not_connected`.

    Args:
        server_id (UUID):
        body (RequestConnectedServerPanelMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | Error | RequestConnectedServerPanelMoveResponse202
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
