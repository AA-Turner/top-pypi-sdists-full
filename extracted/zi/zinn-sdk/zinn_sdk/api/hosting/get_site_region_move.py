from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_region_move_options import SiteRegionMoveOptions
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/region-move".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteRegionMoveOptions | None:
    if response.status_code == 200:
        response_200 = SiteRegionMoveOptions.from_dict(response.json())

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
) -> Response[Error | SiteRegionMoveOptions]:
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
) -> Response[Error | SiteRegionMoveOptions]:
    """The regions this site can move to now, and the move in flight.

     One row per city the site's product line is sold in, minus the city it is in. A city is `available`
    when a server there can take this site now (its line, its pool, room left). A Footprint-Free site
    lists none (that line has no region choice) and a site whose pool runs in one city lists none
    (Magento). `offered` is false until region moves are sold to this account (they are sold only once
    proven reliable). `blocked_reason` says why a move cannot start now; null means it can. No server
    name or address is ever returned. Requires `sites.view`. `docs/88` §1b.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteRegionMoveOptions]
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
) -> Error | SiteRegionMoveOptions | None:
    """The regions this site can move to now, and the move in flight.

     One row per city the site's product line is sold in, minus the city it is in. A city is `available`
    when a server there can take this site now (its line, its pool, room left). A Footprint-Free site
    lists none (that line has no region choice) and a site whose pool runs in one city lists none
    (Magento). `offered` is false until region moves are sold to this account (they are sold only once
    proven reliable). `blocked_reason` says why a move cannot start now; null means it can. No server
    name or address is ever returned. Requires `sites.view`. `docs/88` §1b.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteRegionMoveOptions
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteRegionMoveOptions]:
    """The regions this site can move to now, and the move in flight.

     One row per city the site's product line is sold in, minus the city it is in. A city is `available`
    when a server there can take this site now (its line, its pool, room left). A Footprint-Free site
    lists none (that line has no region choice) and a site whose pool runs in one city lists none
    (Magento). `offered` is false until region moves are sold to this account (they are sold only once
    proven reliable). `blocked_reason` says why a move cannot start now; null means it can. No server
    name or address is ever returned. Requires `sites.view`. `docs/88` §1b.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteRegionMoveOptions]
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
) -> Error | SiteRegionMoveOptions | None:
    """The regions this site can move to now, and the move in flight.

     One row per city the site's product line is sold in, minus the city it is in. A city is `available`
    when a server there can take this site now (its line, its pool, room left). A Footprint-Free site
    lists none (that line has no region choice) and a site whose pool runs in one city lists none
    (Magento). `offered` is false until region moves are sold to this account (they are sold only once
    proven reliable). `blocked_reason` says why a move cannot start now; null means it can. No server
    name or address is ever returned. Requires `sites.view`. `docs/88` §1b.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteRegionMoveOptions
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
