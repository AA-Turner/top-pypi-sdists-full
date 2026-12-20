from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.uptime_heartbeat_create import UptimeHeartbeatCreate
from ...models.uptime_monitor import UptimeMonitor
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: UptimeHeartbeatCreate,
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
        "url": "/v1/uptime/heartbeats",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | UptimeMonitor | None:
    if response.status_code == 201:
        response_201 = UptimeMonitor.from_dict(response.json())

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
) -> Response[Error | UptimeMonitor]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UptimeHeartbeatCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | UptimeMonitor]:
    """Add a heartbeat monitor for a scheduled job (needs `uptime.manage`).

     The job calls the returned `heartbeat.ping_url` each time it runs; no ping within `period_seconds +
    grace_seconds` opens an incident and alerts like a down site, and the next ping closes it. Uses one
    monitor slot. A paid feature: without an uptime pack (or on a trial) the refusal is 422
    `refusal.uptime.heartbeatNeedsPack`; bad timing or no name is 422 `refusal.uptime.heartbeatTiming`.
    Audit-logged.

    Args:
        org_id (UUID | Unset):
        body (UptimeHeartbeatCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UptimeMonitor]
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
    body: UptimeHeartbeatCreate,
    org_id: UUID | Unset = UNSET,
) -> Error | UptimeMonitor | None:
    """Add a heartbeat monitor for a scheduled job (needs `uptime.manage`).

     The job calls the returned `heartbeat.ping_url` each time it runs; no ping within `period_seconds +
    grace_seconds` opens an incident and alerts like a down site, and the next ping closes it. Uses one
    monitor slot. A paid feature: without an uptime pack (or on a trial) the refusal is 422
    `refusal.uptime.heartbeatNeedsPack`; bad timing or no name is 422 `refusal.uptime.heartbeatTiming`.
    Audit-logged.

    Args:
        org_id (UUID | Unset):
        body (UptimeHeartbeatCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UptimeMonitor
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UptimeHeartbeatCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | UptimeMonitor]:
    """Add a heartbeat monitor for a scheduled job (needs `uptime.manage`).

     The job calls the returned `heartbeat.ping_url` each time it runs; no ping within `period_seconds +
    grace_seconds` opens an incident and alerts like a down site, and the next ping closes it. Uses one
    monitor slot. A paid feature: without an uptime pack (or on a trial) the refusal is 422
    `refusal.uptime.heartbeatNeedsPack`; bad timing or no name is 422 `refusal.uptime.heartbeatTiming`.
    Audit-logged.

    Args:
        org_id (UUID | Unset):
        body (UptimeHeartbeatCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UptimeMonitor]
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
    body: UptimeHeartbeatCreate,
    org_id: UUID | Unset = UNSET,
) -> Error | UptimeMonitor | None:
    """Add a heartbeat monitor for a scheduled job (needs `uptime.manage`).

     The job calls the returned `heartbeat.ping_url` each time it runs; no ping within `period_seconds +
    grace_seconds` opens an incident and alerts like a down site, and the next ping closes it. Uses one
    monitor slot. A paid feature: without an uptime pack (or on a trial) the refusal is 422
    `refusal.uptime.heartbeatNeedsPack`; bad timing or no name is 422 `refusal.uptime.heartbeatTiming`.
    Audit-logged.

    Args:
        org_id (UUID | Unset):
        body (UptimeHeartbeatCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UptimeMonitor
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
