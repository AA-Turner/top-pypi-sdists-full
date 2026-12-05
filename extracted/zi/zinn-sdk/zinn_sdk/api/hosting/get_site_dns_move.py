from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_dns_move_state import SiteDnsMoveState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/dns/move".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteDnsMoveState | None:
    if response.status_code == 200:
        response_200 = SiteDnsMoveState.from_dict(response.json())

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
) -> Response[Error | SiteDnsMoveState]:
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
    locale: str | Unset = UNSET,
) -> Response[Error | SiteDnsMoveState]:
    """The DNS providers this site can move to, and its latest DNS move.

     The "Change DNS provider" panel (DAY-0845, owner ruling 2026-11-26). `choices` lists every provider
    this site may move its zone to, the current one excluded: free providers (Footprint-Free only, the
    one line that names a DNS vendor) and paid upgrades (Amazon Route 53, on any line) with their priced
    catalogue row. `move` is the latest move, or `null` if the zone has never been moved (not a 404).
    Empty `choices` for a site whose DNS is the customer's own connected account: that zone is changed
    in their account. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDnsMoveState]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | SiteDnsMoveState | None:
    """The DNS providers this site can move to, and its latest DNS move.

     The "Change DNS provider" panel (DAY-0845, owner ruling 2026-11-26). `choices` lists every provider
    this site may move its zone to, the current one excluded: free providers (Footprint-Free only, the
    one line that names a DNS vendor) and paid upgrades (Amazon Route 53, on any line) with their priced
    catalogue row. `move` is the latest move, or `null` if the zone has never been moved (not a 404).
    Empty `choices` for a site whose DNS is the customer's own connected account: that zone is changed
    in their account. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDnsMoveState
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | SiteDnsMoveState]:
    """The DNS providers this site can move to, and its latest DNS move.

     The "Change DNS provider" panel (DAY-0845, owner ruling 2026-11-26). `choices` lists every provider
    this site may move its zone to, the current one excluded: free providers (Footprint-Free only, the
    one line that names a DNS vendor) and paid upgrades (Amazon Route 53, on any line) with their priced
    catalogue row. `move` is the latest move, or `null` if the zone has never been moved (not a 404).
    Empty `choices` for a site whose DNS is the customer's own connected account: that zone is changed
    in their account. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDnsMoveState]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | SiteDnsMoveState | None:
    """The DNS providers this site can move to, and its latest DNS move.

     The "Change DNS provider" panel (DAY-0845, owner ruling 2026-11-26). `choices` lists every provider
    this site may move its zone to, the current one excluded: free providers (Footprint-Free only, the
    one line that names a DNS vendor) and paid upgrades (Amazon Route 53, on any line) with their priced
    catalogue row. `move` is the latest move, or `null` if the zone has never been moved (not a 404).
    Empty `choices` for a site whose DNS is the customer's own connected account: that zone is changed
    in their account. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDnsMoveState
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            locale=locale,
        )
    ).parsed
