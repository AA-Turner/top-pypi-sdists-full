from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.fleet_action_request import FleetActionRequest
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: FleetActionRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/fleet/servers/{server_id}/action".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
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
    body: FleetActionRequest,
) -> Response[Error]:
    """Run a whitelisted command on a fleet server (staff, audit-logged).

     Restarts are **queued for the host's own agent** to claim and run against a fixed argv — the engine
    never opens a shell and no caller input reaches one. A restart requested on a host that has stopped
    reporting is a `409`, because it would otherwise sit queued forever behind a success toast. `drain`
    / `undrain` are engine-side flips of the placement switch and therefore still work on a silent host
    — which is exactly when an operator needs them. Restarts require staff + `fleet.exec`; drain/undrain
    require staff + `fleet.manage`. Audit-logged either way.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (FleetActionRequest): A whitelisted remote command. The restarts run via the host
            agent and need `fleet.exec`; drain/undrain are engine-side placement flips and need
            `fleet.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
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
    body: FleetActionRequest,
) -> Error | None:
    """Run a whitelisted command on a fleet server (staff, audit-logged).

     Restarts are **queued for the host's own agent** to claim and run against a fixed argv — the engine
    never opens a shell and no caller input reaches one. A restart requested on a host that has stopped
    reporting is a `409`, because it would otherwise sit queued forever behind a success toast. `drain`
    / `undrain` are engine-side flips of the placement switch and therefore still work on a silent host
    — which is exactly when an operator needs them. Restarts require staff + `fleet.exec`; drain/undrain
    require staff + `fleet.manage`. Audit-logged either way.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (FleetActionRequest): A whitelisted remote command. The restarts run via the host
            agent and need `fleet.exec`; drain/undrain are engine-side placement flips and need
            `fleet.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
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
    body: FleetActionRequest,
) -> Response[Error]:
    """Run a whitelisted command on a fleet server (staff, audit-logged).

     Restarts are **queued for the host's own agent** to claim and run against a fixed argv — the engine
    never opens a shell and no caller input reaches one. A restart requested on a host that has stopped
    reporting is a `409`, because it would otherwise sit queued forever behind a success toast. `drain`
    / `undrain` are engine-side flips of the placement switch and therefore still work on a silent host
    — which is exactly when an operator needs them. Restarts require staff + `fleet.exec`; drain/undrain
    require staff + `fleet.manage`. Audit-logged either way.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (FleetActionRequest): A whitelisted remote command. The restarts run via the host
            agent and need `fleet.exec`; drain/undrain are engine-side placement flips and need
            `fleet.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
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
    body: FleetActionRequest,
) -> Error | None:
    """Run a whitelisted command on a fleet server (staff, audit-logged).

     Restarts are **queued for the host's own agent** to claim and run against a fixed argv — the engine
    never opens a shell and no caller input reaches one. A restart requested on a host that has stopped
    reporting is a `409`, because it would otherwise sit queued forever behind a success toast. `drain`
    / `undrain` are engine-side flips of the placement switch and therefore still work on a silent host
    — which is exactly when an operator needs them. Restarts require staff + `fleet.exec`; drain/undrain
    require staff + `fleet.manage`. Audit-logged either way.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (FleetActionRequest): A whitelisted remote command. The restarts run via the host
            agent and need `fleet.exec`; drain/undrain are engine-side placement flips and need
            `fleet.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
