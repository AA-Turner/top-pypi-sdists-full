from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_compute_server_envelope import AdminComputeServerEnvelope
from ...models.admin_terminate_compute_server_body import AdminTerminateComputeServerBody
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: AdminTerminateComputeServerBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/compute/servers/{server_id}/terminate".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminComputeServerEnvelope | Error | None:
    if response.status_code == 202:
        response_202 = AdminComputeServerEnvelope.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminComputeServerEnvelope | Error]:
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
    body: AdminTerminateComputeServerBody,
) -> Response[AdminComputeServerEnvelope | Error]:
    """Staff end a cloud server (delete it at the supplier and close its meter).

     DAY-0364. Starts the same `ComputeTeardownWorkflow` a customer's own cancel starts (licence back,
    renewal off, delete at the supplier — a machine already gone counts as deleted — then the hourly
    meter is rated and settled and the row reaches `terminated`). The org is resolved from the row.
    Staff-only on `abuse.suspend` (the same key as suspend); audit-logged (`compute.server.terminated`,
    with the actor, the server, the org and the reason) BEFORE the workflow starts. Idempotent: a call
    on a server already `terminating` answers `202` with the same row and starts nothing. ⛔ `422` on a
    server already `terminated` (`refusal.compute.alreadyRemoved`), on any status other than `active`
    (`refusal.compute.changedWaitFinishTry`) and on a cluster member
    (`refusal.compute.serverMachineClusterDelete`).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminTerminateComputeServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminComputeServerEnvelope | Error]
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
    body: AdminTerminateComputeServerBody,
) -> AdminComputeServerEnvelope | Error | None:
    """Staff end a cloud server (delete it at the supplier and close its meter).

     DAY-0364. Starts the same `ComputeTeardownWorkflow` a customer's own cancel starts (licence back,
    renewal off, delete at the supplier — a machine already gone counts as deleted — then the hourly
    meter is rated and settled and the row reaches `terminated`). The org is resolved from the row.
    Staff-only on `abuse.suspend` (the same key as suspend); audit-logged (`compute.server.terminated`,
    with the actor, the server, the org and the reason) BEFORE the workflow starts. Idempotent: a call
    on a server already `terminating` answers `202` with the same row and starts nothing. ⛔ `422` on a
    server already `terminated` (`refusal.compute.alreadyRemoved`), on any status other than `active`
    (`refusal.compute.changedWaitFinishTry`) and on a cluster member
    (`refusal.compute.serverMachineClusterDelete`).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminTerminateComputeServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminComputeServerEnvelope | Error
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
    body: AdminTerminateComputeServerBody,
) -> Response[AdminComputeServerEnvelope | Error]:
    """Staff end a cloud server (delete it at the supplier and close its meter).

     DAY-0364. Starts the same `ComputeTeardownWorkflow` a customer's own cancel starts (licence back,
    renewal off, delete at the supplier — a machine already gone counts as deleted — then the hourly
    meter is rated and settled and the row reaches `terminated`). The org is resolved from the row.
    Staff-only on `abuse.suspend` (the same key as suspend); audit-logged (`compute.server.terminated`,
    with the actor, the server, the org and the reason) BEFORE the workflow starts. Idempotent: a call
    on a server already `terminating` answers `202` with the same row and starts nothing. ⛔ `422` on a
    server already `terminated` (`refusal.compute.alreadyRemoved`), on any status other than `active`
    (`refusal.compute.changedWaitFinishTry`) and on a cluster member
    (`refusal.compute.serverMachineClusterDelete`).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminTerminateComputeServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminComputeServerEnvelope | Error]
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
    body: AdminTerminateComputeServerBody,
) -> AdminComputeServerEnvelope | Error | None:
    """Staff end a cloud server (delete it at the supplier and close its meter).

     DAY-0364. Starts the same `ComputeTeardownWorkflow` a customer's own cancel starts (licence back,
    renewal off, delete at the supplier — a machine already gone counts as deleted — then the hourly
    meter is rated and settled and the row reaches `terminated`). The org is resolved from the row.
    Staff-only on `abuse.suspend` (the same key as suspend); audit-logged (`compute.server.terminated`,
    with the actor, the server, the org and the reason) BEFORE the workflow starts. Idempotent: a call
    on a server already `terminating` answers `202` with the same row and starts nothing. ⛔ `422` on a
    server already `terminated` (`refusal.compute.alreadyRemoved`), on any status other than `active`
    (`refusal.compute.changedWaitFinishTry`) and on a cluster member
    (`refusal.compute.serverMachineClusterDelete`).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminTerminateComputeServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminComputeServerEnvelope | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
