from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.uptime_monitor_bulk import UptimeMonitorBulk
from ...models.uptime_monitor_bulk_result import UptimeMonitorBulkResult
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: UptimeMonitorBulk,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/uptime/monitors/bulk",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UptimeMonitorBulkResult | None:
    if response.status_code == 201:
        response_201 = UptimeMonitorBulkResult.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UptimeMonitorBulkResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UptimeMonitorBulk,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | UptimeMonitorBulkResult]:
    """Start watching many pasted web addresses at once.

     Gated on `uptime.manage`. Up to 200 addresses. ⛔ **All or nothing on the allowance**: when the new
    addresses do not fit the organisation's allowance, nothing is created and the answer is the same 422
    refusal a single add gets (`refusal.uptime.monitoringAddresses`, naming used and limit). Addresses
    already watched, repeated in the paste, or not public web addresses are skipped with a reason and
    take no room.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UptimeMonitorBulk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UptimeMonitorBulkResult]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: UptimeMonitorBulk,
    org_id: UUID | Unset = UNSET,
) -> Error | UptimeMonitorBulkResult | None:
    """Start watching many pasted web addresses at once.

     Gated on `uptime.manage`. Up to 200 addresses. ⛔ **All or nothing on the allowance**: when the new
    addresses do not fit the organisation's allowance, nothing is created and the answer is the same 422
    refusal a single add gets (`refusal.uptime.monitoringAddresses`, naming used and limit). Addresses
    already watched, repeated in the paste, or not public web addresses are skipped with a reason and
    take no room.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UptimeMonitorBulk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UptimeMonitorBulkResult
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UptimeMonitorBulk,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | UptimeMonitorBulkResult]:
    """Start watching many pasted web addresses at once.

     Gated on `uptime.manage`. Up to 200 addresses. ⛔ **All or nothing on the allowance**: when the new
    addresses do not fit the organisation's allowance, nothing is created and the answer is the same 422
    refusal a single add gets (`refusal.uptime.monitoringAddresses`, naming used and limit). Addresses
    already watched, repeated in the paste, or not public web addresses are skipped with a reason and
    take no room.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UptimeMonitorBulk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UptimeMonitorBulkResult]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: UptimeMonitorBulk,
    org_id: UUID | Unset = UNSET,
) -> Error | UptimeMonitorBulkResult | None:
    """Start watching many pasted web addresses at once.

     Gated on `uptime.manage`. Up to 200 addresses. ⛔ **All or nothing on the allowance**: when the new
    addresses do not fit the organisation's allowance, nothing is created and the answer is the same 422
    refusal a single add gets (`refusal.uptime.monitoringAddresses`, naming used and limit). Addresses
    already watched, repeated in the paste, or not public web addresses are skipped with a reason and
    take no room.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UptimeMonitorBulk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UptimeMonitorBulkResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
