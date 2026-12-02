from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.uptime_monitor_list import UptimeMonitorList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/uptime/monitors",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UptimeMonitorList | None:
    if response.status_code == 200:
        response_200 = UptimeMonitorList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UptimeMonitorList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | UptimeMonitorList]:
    """The web addresses this organisation has asked us to watch.

     Every monitored URL in scope with its current state and its 30-day headline numbers, plus the
    organisation's allowance. ⛔ `summary.uptime_percent` is **null** until there is anything to divide,
    and `summary.checks` travels beside it so a client can render "not enough data yet" rather than a
    confident 100% — a monitor added a minute ago has proved nothing. Gated on `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UptimeMonitorList]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | UptimeMonitorList | None:
    """The web addresses this organisation has asked us to watch.

     Every monitored URL in scope with its current state and its 30-day headline numbers, plus the
    organisation's allowance. ⛔ `summary.uptime_percent` is **null** until there is anything to divide,
    and `summary.checks` travels beside it so a client can render "not enough data yet" rather than a
    confident 100% — a monitor added a minute ago has proved nothing. Gated on `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UptimeMonitorList
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | UptimeMonitorList]:
    """The web addresses this organisation has asked us to watch.

     Every monitored URL in scope with its current state and its 30-day headline numbers, plus the
    organisation's allowance. ⛔ `summary.uptime_percent` is **null** until there is anything to divide,
    and `summary.checks` travels beside it so a client can render "not enough data yet" rather than a
    confident 100% — a monitor added a minute ago has proved nothing. Gated on `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UptimeMonitorList]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | UptimeMonitorList | None:
    """The web addresses this organisation has asked us to watch.

     Every monitored URL in scope with its current state and its 30-day headline numbers, plus the
    organisation's allowance. ⛔ `summary.uptime_percent` is **null** until there is anything to divide,
    and `summary.checks` travels beside it so a client can render "not enough data yet" rather than a
    confident 100% — a monitor added a minute ago has proved nothing. Gated on `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UptimeMonitorList
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
