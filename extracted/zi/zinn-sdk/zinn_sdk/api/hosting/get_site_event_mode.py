from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_event_mode import SiteEventMode
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/event-mode".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteEventMode | None:
    if response.status_code == 200:
        response_200 = SiteEventMode.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteEventMode]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteEventMode]:
    """Read a website's event mode offer, its booked window and its last reports.

     Event mode (P7-261, [A269]): for a booked window the website gets two more rungs of CPU, memory, I/O
    and entry processes on its server, then goes back to its plan by itself, and a report of the window
    (page views, peak daily visitors, response times, requests that met a limit) is sent afterwards.
    Three windows are sold: 24 hours (`event_mode_24h`, USD 2.99), 3 days (`event_mode_3d`, USD 5.99)
    and 7 days (`event_mode_7d`, USD 9.99), quoted in the caller's currency. Offered only for a live
    website on our own servers, and never to a reseller's client. Returns the windows and their prices,
    the window booked now (awaiting payment, scheduled or active) and the last five finished windows
    with their reports. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteEventMode]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteEventMode | None:
    """Read a website's event mode offer, its booked window and its last reports.

     Event mode (P7-261, [A269]): for a booked window the website gets two more rungs of CPU, memory, I/O
    and entry processes on its server, then goes back to its plan by itself, and a report of the window
    (page views, peak daily visitors, response times, requests that met a limit) is sent afterwards.
    Three windows are sold: 24 hours (`event_mode_24h`, USD 2.99), 3 days (`event_mode_3d`, USD 5.99)
    and 7 days (`event_mode_7d`, USD 9.99), quoted in the caller's currency. Offered only for a live
    website on our own servers, and never to a reseller's client. Returns the windows and their prices,
    the window booked now (awaiting payment, scheduled or active) and the last five finished windows
    with their reports. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteEventMode
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteEventMode]:
    """Read a website's event mode offer, its booked window and its last reports.

     Event mode (P7-261, [A269]): for a booked window the website gets two more rungs of CPU, memory, I/O
    and entry processes on its server, then goes back to its plan by itself, and a report of the window
    (page views, peak daily visitors, response times, requests that met a limit) is sent afterwards.
    Three windows are sold: 24 hours (`event_mode_24h`, USD 2.99), 3 days (`event_mode_3d`, USD 5.99)
    and 7 days (`event_mode_7d`, USD 9.99), quoted in the caller's currency. Offered only for a live
    website on our own servers, and never to a reseller's client. Returns the windows and their prices,
    the window booked now (awaiting payment, scheduled or active) and the last five finished windows
    with their reports. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteEventMode]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteEventMode | None:
    """Read a website's event mode offer, its booked window and its last reports.

     Event mode (P7-261, [A269]): for a booked window the website gets two more rungs of CPU, memory, I/O
    and entry processes on its server, then goes back to its plan by itself, and a report of the window
    (page views, peak daily visitors, response times, requests that met a limit) is sent afterwards.
    Three windows are sold: 24 hours (`event_mode_24h`, USD 2.99), 3 days (`event_mode_3d`, USD 5.99)
    and 7 days (`event_mode_7d`, USD 9.99), quoted in the caller's currency. Offered only for a live
    website on our own servers, and never to a reseller's client. Returns the windows and their prices,
    the window booked now (awaiting payment, scheduled or active) and the last five finished windows
    with their reports. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteEventMode
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
