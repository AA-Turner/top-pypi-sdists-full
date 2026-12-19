from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_daemon_create import ComputeServerDaemonCreate
from ...models.compute_server_daemons import ComputeServerDaemons
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputeServerDaemonCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/daemons".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerDaemons | Error | None:
    if response.status_code == 201:
        response_201 = ComputeServerDaemons.from_dict(response.json())

        return response_201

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
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServerDaemons | Error]:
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
    body: ComputeServerDaemonCreate,
) -> Response[ComputeServerDaemons | Error]:
    """Keep a new background process running on your server.

     Starts `processes` copies of `command` as the server's login user (never root) in `directory` (a
    folder inside that user's home; empty means the home folder), restarts them when they stop and
    starts them at boot. A process's `id` is derived from its name, so a name already in use is refused
    (`409`), never replaced. Audit-logged. Requires `sites.panel_access`; `404` for a server that is not
    the caller's or not run by the platform; `409` for a taken name or a server at its process limit;
    `422` for a field the server would refuse; `503` when the server did not answer (nothing changed).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerDaemonCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerDaemons | Error]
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
    body: ComputeServerDaemonCreate,
) -> ComputeServerDaemons | Error | None:
    """Keep a new background process running on your server.

     Starts `processes` copies of `command` as the server's login user (never root) in `directory` (a
    folder inside that user's home; empty means the home folder), restarts them when they stop and
    starts them at boot. A process's `id` is derived from its name, so a name already in use is refused
    (`409`), never replaced. Audit-logged. Requires `sites.panel_access`; `404` for a server that is not
    the caller's or not run by the platform; `409` for a taken name or a server at its process limit;
    `422` for a field the server would refuse; `503` when the server did not answer (nothing changed).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerDaemonCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerDaemons | Error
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
    body: ComputeServerDaemonCreate,
) -> Response[ComputeServerDaemons | Error]:
    """Keep a new background process running on your server.

     Starts `processes` copies of `command` as the server's login user (never root) in `directory` (a
    folder inside that user's home; empty means the home folder), restarts them when they stop and
    starts them at boot. A process's `id` is derived from its name, so a name already in use is refused
    (`409`), never replaced. Audit-logged. Requires `sites.panel_access`; `404` for a server that is not
    the caller's or not run by the platform; `409` for a taken name or a server at its process limit;
    `422` for a field the server would refuse; `503` when the server did not answer (nothing changed).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerDaemonCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerDaemons | Error]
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
    body: ComputeServerDaemonCreate,
) -> ComputeServerDaemons | Error | None:
    """Keep a new background process running on your server.

     Starts `processes` copies of `command` as the server's login user (never root) in `directory` (a
    folder inside that user's home; empty means the home folder), restarts them when they stop and
    starts them at boot. A process's `id` is derived from its name, so a name already in use is refused
    (`409`), never replaced. Audit-logged. Requires `sites.panel_access`; `404` for a server that is not
    the caller's or not run by the platform; `409` for a taken name or a server at its process limit;
    `422` for a field the server would refuse; `503` when the server did not answer (nothing changed).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerDaemonCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerDaemons | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
