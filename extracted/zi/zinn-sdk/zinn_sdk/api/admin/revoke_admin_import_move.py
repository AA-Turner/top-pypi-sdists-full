from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_import_revoke import AdminImportRevoke
from ...models.error import Error
from ...models.revoke_admin_import_move_response_200 import RevokeAdminImportMoveResponse200
from ...types import Response


def _get_kwargs(
    move_ref: str,
    *,
    body: AdminImportRevoke,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/mail/import-moves/{move_ref}/revoke".format(
            move_ref=quote(str(move_ref), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RevokeAdminImportMoveResponse200 | None:
    if response.status_code == 200:
        response_200 = RevokeAdminImportMoveResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RevokeAdminImportMoveResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    move_ref: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminImportRevoke,
) -> Response[Error | RevokeAdminImportMoveResponse200]:
    """Revoke every live import credential of a move.

     For a move that was cancelled or finished. Audited per credential. Requires the staff key
    `platform.mail_relay.manage`.

    Args:
        move_ref (str):
        body (AdminImportRevoke):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RevokeAdminImportMoveResponse200]
    """

    kwargs = _get_kwargs(
        move_ref=move_ref,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    move_ref: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminImportRevoke,
) -> Error | RevokeAdminImportMoveResponse200 | None:
    """Revoke every live import credential of a move.

     For a move that was cancelled or finished. Audited per credential. Requires the staff key
    `platform.mail_relay.manage`.

    Args:
        move_ref (str):
        body (AdminImportRevoke):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RevokeAdminImportMoveResponse200
    """

    return sync_detailed(
        move_ref=move_ref,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    move_ref: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminImportRevoke,
) -> Response[Error | RevokeAdminImportMoveResponse200]:
    """Revoke every live import credential of a move.

     For a move that was cancelled or finished. Audited per credential. Requires the staff key
    `platform.mail_relay.manage`.

    Args:
        move_ref (str):
        body (AdminImportRevoke):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RevokeAdminImportMoveResponse200]
    """

    kwargs = _get_kwargs(
        move_ref=move_ref,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    move_ref: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminImportRevoke,
) -> Error | RevokeAdminImportMoveResponse200 | None:
    """Revoke every live import credential of a move.

     For a move that was cancelled or finished. Audited per credential. Requires the staff key
    `platform.mail_relay.manage`.

    Args:
        move_ref (str):
        body (AdminImportRevoke):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RevokeAdminImportMoveResponse200
    """

    return (
        await asyncio_detailed(
            move_ref=move_ref,
            client=client,
            body=body,
        )
    ).parsed
