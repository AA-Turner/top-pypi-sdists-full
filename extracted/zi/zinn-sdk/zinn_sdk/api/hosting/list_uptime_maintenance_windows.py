from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.uptime_maintenance_window_list import UptimeMaintenanceWindowList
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
        "url": "/v1/uptime/maintenance-windows",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UptimeMaintenanceWindowList | None:
    if response.status_code == 200:
        response_200 = UptimeMaintenanceWindowList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UptimeMaintenanceWindowList]:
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
) -> Response[Error | UptimeMaintenanceWindowList]:
    """The organisation's planned maintenance windows for its uptime monitors.

     Inside an active window a failed check is recorded as a maintenance check: no failure, no incident,
    no alert, and the hour still counts as checked. A window with no `monitor_id` covers every monitor
    in the organisation. `next_starts_at`/`next_ends_at` are the occurrence running now or starting next
    (null once a window is over for good). Gated on `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UptimeMaintenanceWindowList]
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
) -> Error | UptimeMaintenanceWindowList | None:
    """The organisation's planned maintenance windows for its uptime monitors.

     Inside an active window a failed check is recorded as a maintenance check: no failure, no incident,
    no alert, and the hour still counts as checked. A window with no `monitor_id` covers every monitor
    in the organisation. `next_starts_at`/`next_ends_at` are the occurrence running now or starting next
    (null once a window is over for good). Gated on `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UptimeMaintenanceWindowList
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | UptimeMaintenanceWindowList]:
    """The organisation's planned maintenance windows for its uptime monitors.

     Inside an active window a failed check is recorded as a maintenance check: no failure, no incident,
    no alert, and the hour still counts as checked. A window with no `monitor_id` covers every monitor
    in the organisation. `next_starts_at`/`next_ends_at` are the occurrence running now or starting next
    (null once a window is over for good). Gated on `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UptimeMaintenanceWindowList]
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
) -> Error | UptimeMaintenanceWindowList | None:
    """The organisation's planned maintenance windows for its uptime monitors.

     Inside an active window a failed check is recorded as a maintenance check: no failure, no incident,
    no alert, and the hour still counts as checked. A window with no `monitor_id` covers every monitor
    in the organisation. `next_starts_at`/`next_ends_at` are the occurrence running now or starting next
    (null once a window is over for good). Gated on `sites.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UptimeMaintenanceWindowList
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
