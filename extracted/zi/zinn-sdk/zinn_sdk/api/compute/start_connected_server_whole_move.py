from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_refusal import ConnectRefusal
from ...models.error import Error
from ...models.start_connected_server_whole_move_body import StartConnectedServerWholeMoveBody
from ...models.start_connected_server_whole_move_response_202 import StartConnectedServerWholeMoveResponse202
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: StartConnectedServerWholeMoveBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/connected-servers/{server_id}/panel-move/whole-server".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectRefusal | Error | StartConnectedServerWholeMoveResponse202 | None:
    if response.status_code == 202:
        response_202 = StartConnectedServerWholeMoveResponse202.from_dict(response.json())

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
) -> Response[ConnectRefusal | Error | StartConnectedServerWholeMoveResponse202]:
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
    body: StartConnectedServerWholeMoveBody,
) -> Response[ConnectRefusal | Error | StartConnectedServerWholeMoveResponse202]:
    """Move EVERY account on a cPanel or Plesk server onto one of your own servers, free (P092).

     Only with `confirm=true`. The accounts are listed on the source box and each becomes a site on
    `target_server_id` (one of the organisation's own servers), copied by the same site migration the
    single-site move uses, a few at a time. Nothing on the source box is deleted. An account that cannot
    be moved is HELD with its reason and the rest carry on. It charges nothing. Needs `sites.create`.
    Audited `compute.panel_server_move.requested` (metadata `move_id`, `target`, `panel`). `409` codes:
    `move_confirm_required`, `panel_move_unsupported_panel`, `panel_move_needs_access`,
    `panel_move_target_not_ready`, `panel_move_already_running`, `panel_move_mail_not_moved`,
    `not_in_good_standing`.

    Args:
        server_id (UUID):
        body (StartConnectedServerWholeMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | Error | StartConnectedServerWholeMoveResponse202]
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
    body: StartConnectedServerWholeMoveBody,
) -> ConnectRefusal | Error | StartConnectedServerWholeMoveResponse202 | None:
    """Move EVERY account on a cPanel or Plesk server onto one of your own servers, free (P092).

     Only with `confirm=true`. The accounts are listed on the source box and each becomes a site on
    `target_server_id` (one of the organisation's own servers), copied by the same site migration the
    single-site move uses, a few at a time. Nothing on the source box is deleted. An account that cannot
    be moved is HELD with its reason and the rest carry on. It charges nothing. Needs `sites.create`.
    Audited `compute.panel_server_move.requested` (metadata `move_id`, `target`, `panel`). `409` codes:
    `move_confirm_required`, `panel_move_unsupported_panel`, `panel_move_needs_access`,
    `panel_move_target_not_ready`, `panel_move_already_running`, `panel_move_mail_not_moved`,
    `not_in_good_standing`.

    Args:
        server_id (UUID):
        body (StartConnectedServerWholeMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | Error | StartConnectedServerWholeMoveResponse202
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
    body: StartConnectedServerWholeMoveBody,
) -> Response[ConnectRefusal | Error | StartConnectedServerWholeMoveResponse202]:
    """Move EVERY account on a cPanel or Plesk server onto one of your own servers, free (P092).

     Only with `confirm=true`. The accounts are listed on the source box and each becomes a site on
    `target_server_id` (one of the organisation's own servers), copied by the same site migration the
    single-site move uses, a few at a time. Nothing on the source box is deleted. An account that cannot
    be moved is HELD with its reason and the rest carry on. It charges nothing. Needs `sites.create`.
    Audited `compute.panel_server_move.requested` (metadata `move_id`, `target`, `panel`). `409` codes:
    `move_confirm_required`, `panel_move_unsupported_panel`, `panel_move_needs_access`,
    `panel_move_target_not_ready`, `panel_move_already_running`, `panel_move_mail_not_moved`,
    `not_in_good_standing`.

    Args:
        server_id (UUID):
        body (StartConnectedServerWholeMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | Error | StartConnectedServerWholeMoveResponse202]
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
    body: StartConnectedServerWholeMoveBody,
) -> ConnectRefusal | Error | StartConnectedServerWholeMoveResponse202 | None:
    """Move EVERY account on a cPanel or Plesk server onto one of your own servers, free (P092).

     Only with `confirm=true`. The accounts are listed on the source box and each becomes a site on
    `target_server_id` (one of the organisation's own servers), copied by the same site migration the
    single-site move uses, a few at a time. Nothing on the source box is deleted. An account that cannot
    be moved is HELD with its reason and the rest carry on. It charges nothing. Needs `sites.create`.
    Audited `compute.panel_server_move.requested` (metadata `move_id`, `target`, `panel`). `409` codes:
    `move_confirm_required`, `panel_move_unsupported_panel`, `panel_move_needs_access`,
    `panel_move_target_not_ready`, `panel_move_already_running`, `panel_move_mail_not_moved`,
    `not_in_good_standing`.

    Args:
        server_id (UUID):
        body (StartConnectedServerWholeMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | Error | StartConnectedServerWholeMoveResponse202
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
