from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_refusal import ConnectRefusal
from ...models.error import Error
from ...models.import_connected_server_sites_body import ImportConnectedServerSitesBody
from ...models.import_connected_server_sites_response_201 import ImportConnectedServerSitesResponse201
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ImportConnectedServerSitesBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/connected-servers/{server_id}/import".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectRefusal | Error | ImportConnectedServerSitesResponse201 | None:
    if response.status_code == 201:
        response_201 = ImportConnectedServerSitesResponse201.from_dict(response.json())

        return response_201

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
) -> Response[ConnectRefusal | Error | ImportConnectedServerSitesResponse201]:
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
    body: ImportConnectedServerSitesBody,
) -> Response[ConnectRefusal | Error | ImportConnectedServerSitesResponse201]:
    """Add sites found on a connected server to the dashboard (ANS-049).

     Only domains the agent reported, only with `confirm=true`, all or nothing, idempotent. Each becomes
    an external site that keeps serving from the customer's own web server: never converged, never
    billed as a slot, nothing on the machine touched. Needs `sites.create`. Audited
    `compute.connected_server.import_sites` (metadata `imported`). `409` codes:
    `import_confirm_required`, `not_connected`, `nothing_chosen`, `domain_not_discovered`,
    `domain_taken` (the domain is already a site in another account).

    Args:
        server_id (UUID):
        body (ImportConnectedServerSitesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | Error | ImportConnectedServerSitesResponse201]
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
    body: ImportConnectedServerSitesBody,
) -> ConnectRefusal | Error | ImportConnectedServerSitesResponse201 | None:
    """Add sites found on a connected server to the dashboard (ANS-049).

     Only domains the agent reported, only with `confirm=true`, all or nothing, idempotent. Each becomes
    an external site that keeps serving from the customer's own web server: never converged, never
    billed as a slot, nothing on the machine touched. Needs `sites.create`. Audited
    `compute.connected_server.import_sites` (metadata `imported`). `409` codes:
    `import_confirm_required`, `not_connected`, `nothing_chosen`, `domain_not_discovered`,
    `domain_taken` (the domain is already a site in another account).

    Args:
        server_id (UUID):
        body (ImportConnectedServerSitesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | Error | ImportConnectedServerSitesResponse201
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
    body: ImportConnectedServerSitesBody,
) -> Response[ConnectRefusal | Error | ImportConnectedServerSitesResponse201]:
    """Add sites found on a connected server to the dashboard (ANS-049).

     Only domains the agent reported, only with `confirm=true`, all or nothing, idempotent. Each becomes
    an external site that keeps serving from the customer's own web server: never converged, never
    billed as a slot, nothing on the machine touched. Needs `sites.create`. Audited
    `compute.connected_server.import_sites` (metadata `imported`). `409` codes:
    `import_confirm_required`, `not_connected`, `nothing_chosen`, `domain_not_discovered`,
    `domain_taken` (the domain is already a site in another account).

    Args:
        server_id (UUID):
        body (ImportConnectedServerSitesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectRefusal | Error | ImportConnectedServerSitesResponse201]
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
    body: ImportConnectedServerSitesBody,
) -> ConnectRefusal | Error | ImportConnectedServerSitesResponse201 | None:
    """Add sites found on a connected server to the dashboard (ANS-049).

     Only domains the agent reported, only with `confirm=true`, all or nothing, idempotent. Each becomes
    an external site that keeps serving from the customer's own web server: never converged, never
    billed as a slot, nothing on the machine touched. Needs `sites.create`. Audited
    `compute.connected_server.import_sites` (metadata `imported`). `409` codes:
    `import_confirm_required`, `not_connected`, `nothing_chosen`, `domain_not_discovered`,
    `domain_taken` (the domain is already a site in another account).

    Args:
        server_id (UUID):
        body (ImportConnectedServerSitesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectRefusal | Error | ImportConnectedServerSitesResponse201
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
