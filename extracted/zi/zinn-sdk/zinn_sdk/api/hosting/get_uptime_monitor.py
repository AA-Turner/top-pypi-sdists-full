from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.uptime_monitor_detail import UptimeMonitorDetail
from ...types import UNSET, Response, Unset


def _get_kwargs(
    monitor_id: UUID,
    *,
    hours: int | Unset = 168,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["hours"] = hours

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/uptime/monitors/{monitor_id}".format(
            monitor_id=quote(str(monitor_id), safe=""),
        ),
        "params": params,
    }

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

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
    hours: int | Unset = 168,
) -> Response[Error | UptimeMonitorDetail]:
    """One monitored address, with its history.

     The monitor, its hourly uptime and response-time history, its incidents, its Core Web Vitals
    readings, and — when its measured health warrants one — a migration offer. ⛔ Unknown ids answer
    **404, never 403**: a 403 would confirm the id exists and belongs to somebody else. Gated on
    `sites.view`.

    Args:
        monitor_id (UUID):
        hours (int | Unset):  Default: 168.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UptimeMonitorDetail]
    """

    kwargs = _get_kwargs(
        monitor_id=monitor_id,
        hours=hours,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    monitor_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    hours: int | Unset = 168,
) -> Error | UptimeMonitorDetail | None:
    """One monitored address, with its history.

     The monitor, its hourly uptime and response-time history, its incidents, its Core Web Vitals
    readings, and — when its measured health warrants one — a migration offer. ⛔ Unknown ids answer
    **404, never 403**: a 403 would confirm the id exists and belongs to somebody else. Gated on
    `sites.view`.

    Args:
        monitor_id (UUID):
        hours (int | Unset):  Default: 168.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UptimeMonitorDetail
    """

    return sync_detailed(
        monitor_id=monitor_id,
        client=client,
        hours=hours,
    ).parsed


async def asyncio_detailed(
    monitor_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    hours: int | Unset = 168,
) -> Response[Error | UptimeMonitorDetail]:
    """One monitored address, with its history.

     The monitor, its hourly uptime and response-time history, its incidents, its Core Web Vitals
    readings, and — when its measured health warrants one — a migration offer. ⛔ Unknown ids answer
    **404, never 403**: a 403 would confirm the id exists and belongs to somebody else. Gated on
    `sites.view`.

    Args:
        monitor_id (UUID):
        hours (int | Unset):  Default: 168.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UptimeMonitorDetail]
    """

    kwargs = _get_kwargs(
        monitor_id=monitor_id,
        hours=hours,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    monitor_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    hours: int | Unset = 168,
) -> Error | UptimeMonitorDetail | None:
    """One monitored address, with its history.

     The monitor, its hourly uptime and response-time history, its incidents, its Core Web Vitals
    readings, and — when its measured health warrants one — a migration offer. ⛔ Unknown ids answer
    **404, never 403**: a 403 would confirm the id exists and belongs to somebody else. Gated on
    `sites.view`.

    Args:
        monitor_id (UUID):
        hours (int | Unset):  Default: 168.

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
            hours=hours,
        )
    ).parsed
