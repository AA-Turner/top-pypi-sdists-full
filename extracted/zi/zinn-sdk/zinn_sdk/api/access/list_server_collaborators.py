from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_server_collaborators_response_200 import ListServerCollaboratorsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    server_id: UUID,
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/collaborators".format(
            server_id=quote(str(server_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListServerCollaboratorsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListServerCollaboratorsResponse200.from_dict(response.json())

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
) -> Response[Error | ListServerCollaboratorsResponse200]:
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
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListServerCollaboratorsResponse200]:
    """Who this cloud server is shared with.

     Per-server collaborators (DAY-0964): one person's access to ONE cloud server rather than to the
    whole organisation. Every grant on this server, newest first, pending, live and lapsed alike (a
    revoked grant is kept for the audit question).

    ⛔ Gated on `sites.collaborators.manage`, the same owner-only authority as sharing a site: among the
    customer roles only `owner` holds it, because a developer who could share a server could share it
    with themselves. A server outside the caller's organisation answers `404`, never `403` (no existence
    oracle), and a collaborator cannot read the guest list of the server they were lent.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListServerCollaboratorsResponse200]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListServerCollaboratorsResponse200 | None:
    """Who this cloud server is shared with.

     Per-server collaborators (DAY-0964): one person's access to ONE cloud server rather than to the
    whole organisation. Every grant on this server, newest first, pending, live and lapsed alike (a
    revoked grant is kept for the audit question).

    ⛔ Gated on `sites.collaborators.manage`, the same owner-only authority as sharing a site: among the
    customer roles only `owner` holds it, because a developer who could share a server could share it
    with themselves. A server outside the caller's organisation answers `404`, never `403` (no existence
    oracle), and a collaborator cannot read the guest list of the server they were lent.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListServerCollaboratorsResponse200
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListServerCollaboratorsResponse200]:
    """Who this cloud server is shared with.

     Per-server collaborators (DAY-0964): one person's access to ONE cloud server rather than to the
    whole organisation. Every grant on this server, newest first, pending, live and lapsed alike (a
    revoked grant is kept for the audit question).

    ⛔ Gated on `sites.collaborators.manage`, the same owner-only authority as sharing a site: among the
    customer roles only `owner` holds it, because a developer who could share a server could share it
    with themselves. A server outside the caller's organisation answers `404`, never `403` (no existence
    oracle), and a collaborator cannot read the guest list of the server they were lent.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListServerCollaboratorsResponse200]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListServerCollaboratorsResponse200 | None:
    """Who this cloud server is shared with.

     Per-server collaborators (DAY-0964): one person's access to ONE cloud server rather than to the
    whole organisation. Every grant on this server, newest first, pending, live and lapsed alike (a
    revoked grant is kept for the audit question).

    ⛔ Gated on `sites.collaborators.manage`, the same owner-only authority as sharing a site: among the
    customer roles only `owner` holds it, because a developer who could share a server could share it
    with themselves. A server outside the caller's organisation answers `404`, never `403` (no existence
    oracle), and a collaborator cannot read the guest list of the server they were lent.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListServerCollaboratorsResponse200
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
