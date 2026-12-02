from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_compute_server_envelope import AdminComputeServerEnvelope
from ...models.error import Error
from ...models.set_admin_compute_server_comp_backups_body import SetAdminComputeServerCompBackupsBody
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: SetAdminComputeServerCompBackupsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/compute/servers/{server_id}/comp-backups".format(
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
    if response.status_code == 200:
        response_200 = AdminComputeServerEnvelope.from_dict(response.json())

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
    body: SetAdminComputeServerCompBackupsBody,
) -> Response[AdminComputeServerEnvelope | Error]:
    """Tick or untick free backups on a server staff gave away.

     DAY-0157 (owner ruling 2026-11-18, "Staff tick per server"): backups are switched on without a
    charge ONLY on a server staff ticked here (or in the free-server form), and only while the account
    is active. ⛔ `422` on a server an order line bills or that is billed by the hour: there the tick
    would mean nothing. Staff-only on `billing.entitlement.manage`; audit-logged
    (`compute.server.comp_backups_set`) with the reason, before the row changes.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetAdminComputeServerCompBackupsBody):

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
    body: SetAdminComputeServerCompBackupsBody,
) -> AdminComputeServerEnvelope | Error | None:
    """Tick or untick free backups on a server staff gave away.

     DAY-0157 (owner ruling 2026-11-18, "Staff tick per server"): backups are switched on without a
    charge ONLY on a server staff ticked here (or in the free-server form), and only while the account
    is active. ⛔ `422` on a server an order line bills or that is billed by the hour: there the tick
    would mean nothing. Staff-only on `billing.entitlement.manage`; audit-logged
    (`compute.server.comp_backups_set`) with the reason, before the row changes.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetAdminComputeServerCompBackupsBody):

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
    body: SetAdminComputeServerCompBackupsBody,
) -> Response[AdminComputeServerEnvelope | Error]:
    """Tick or untick free backups on a server staff gave away.

     DAY-0157 (owner ruling 2026-11-18, "Staff tick per server"): backups are switched on without a
    charge ONLY on a server staff ticked here (or in the free-server form), and only while the account
    is active. ⛔ `422` on a server an order line bills or that is billed by the hour: there the tick
    would mean nothing. Staff-only on `billing.entitlement.manage`; audit-logged
    (`compute.server.comp_backups_set`) with the reason, before the row changes.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetAdminComputeServerCompBackupsBody):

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
    body: SetAdminComputeServerCompBackupsBody,
) -> AdminComputeServerEnvelope | Error | None:
    """Tick or untick free backups on a server staff gave away.

     DAY-0157 (owner ruling 2026-11-18, "Staff tick per server"): backups are switched on without a
    charge ONLY on a server staff ticked here (or in the free-server form), and only while the account
    is active. ⛔ `422` on a server an order line bills or that is billed by the hour: there the tick
    would mean nothing. Staff-only on `billing.entitlement.manage`; audit-logged
    (`compute.server.comp_backups_set`) with the reason, before the row changes.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetAdminComputeServerCompBackupsBody):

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
