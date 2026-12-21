from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.uptime_monitor_detail import UptimeMonitorDetail
from ...models.uptime_monitor_update import UptimeMonitorUpdate
from ...types import Response


def _get_kwargs(
    monitor_id: UUID,
    *,
    body: UptimeMonitorUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/uptime/monitors/{monitor_id}".format(
            monitor_id=quote(str(monitor_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UptimeMonitorDetail | None:
    if response.status_code == 200:
        response_200 = UptimeMonitorDetail.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UptimeMonitorDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    monitor_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UptimeMonitorUpdate,
) -> Response[Error | UptimeMonitorDetail]:
    """Pause, resume, rename, change the expected text or set where an address is checked from.

     Gated on `uptime.manage`. ⛔ The **URL cannot be changed**: a monitor's Core Web Vitals readings are
    joined back to it by that canonical string, so a mutable URL would silently re-point a monitor at
    another address's history. Change an address by deleting the monitor and adding another. Pausing
    closes any open incident, so a paused monitor cannot accrue an outage out of us not looking.

    Args:
        monitor_id (UUID):
        body (UptimeMonitorUpdate): ⛔ The URL is deliberately absent — see `updateUptimeMonitor`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UptimeMonitorDetail]
    """

    kwargs = _get_kwargs(
        monitor_id=monitor_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    monitor_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UptimeMonitorUpdate,
) -> Error | UptimeMonitorDetail | None:
    """Pause, resume, rename, change the expected text or set where an address is checked from.

     Gated on `uptime.manage`. ⛔ The **URL cannot be changed**: a monitor's Core Web Vitals readings are
    joined back to it by that canonical string, so a mutable URL would silently re-point a monitor at
    another address's history. Change an address by deleting the monitor and adding another. Pausing
    closes any open incident, so a paused monitor cannot accrue an outage out of us not looking.

    Args:
        monitor_id (UUID):
        body (UptimeMonitorUpdate): ⛔ The URL is deliberately absent — see `updateUptimeMonitor`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UptimeMonitorDetail
    """

    return sync_detailed(
        monitor_id=monitor_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    monitor_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UptimeMonitorUpdate,
) -> Response[Error | UptimeMonitorDetail]:
    """Pause, resume, rename, change the expected text or set where an address is checked from.

     Gated on `uptime.manage`. ⛔ The **URL cannot be changed**: a monitor's Core Web Vitals readings are
    joined back to it by that canonical string, so a mutable URL would silently re-point a monitor at
    another address's history. Change an address by deleting the monitor and adding another. Pausing
    closes any open incident, so a paused monitor cannot accrue an outage out of us not looking.

    Args:
        monitor_id (UUID):
        body (UptimeMonitorUpdate): ⛔ The URL is deliberately absent — see `updateUptimeMonitor`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UptimeMonitorDetail]
    """

    kwargs = _get_kwargs(
        monitor_id=monitor_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    monitor_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UptimeMonitorUpdate,
) -> Error | UptimeMonitorDetail | None:
    """Pause, resume, rename, change the expected text or set where an address is checked from.

     Gated on `uptime.manage`. ⛔ The **URL cannot be changed**: a monitor's Core Web Vitals readings are
    joined back to it by that canonical string, so a mutable URL would silently re-point a monitor at
    another address's history. Change an address by deleting the monitor and adding another. Pausing
    closes any open incident, so a paused monitor cannot accrue an outage out of us not looking.

    Args:
        monitor_id (UUID):
        body (UptimeMonitorUpdate): ⛔ The URL is deliberately absent — see `updateUptimeMonitor`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UptimeMonitorDetail
    """

    return (
        await asyncio_detailed(
            monitor_id=monitor_id,
            client=client,
            body=body,
        )
    ).parsed
