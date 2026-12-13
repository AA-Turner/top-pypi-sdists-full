from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_analytics import SiteCdnAnalytics
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    days: int | Unset = 7,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["days"] = days

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/cdn/analytics".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCdnAnalytics | None:
    if response.status_code == 200:
        response_200 = SiteCdnAnalytics.from_dict(response.json())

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

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())

        return response_502

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteCdnAnalytics]:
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
    days: int | Unset = 7,
) -> Response[Error | SiteCdnAnalytics]:
    """Read edge traffic for a site's CDN zone.

     Daily requests, bytes, cache hits, threats and unique visitors as counted **at the CDN edge**, for a
    site on Cloudflare, Bunny or CDN77. A figure the site's CDN does not count is `null`, never `0`.
    Answers are cached for a minute per site and window. A preview site on the shared preview address is
    refused with `422` (its zone's traffic is every preview site's).

    This is not the same measurement as `/v1/sites/{siteId}/cdn/statistics`, and the two will not agree.
    That endpoint reports the hosting platform's own edge cache for a site on a managed hosting plan;
    this one reports the CDN zone's. A site may have one, the other, both or neither, and they are
    counted at different edges — collapsing them into one number would invent a figure that is true of
    neither. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        days (int | Unset):  Default: 7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnAnalytics]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        days=days,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 7,
) -> Error | SiteCdnAnalytics | None:
    """Read edge traffic for a site's CDN zone.

     Daily requests, bytes, cache hits, threats and unique visitors as counted **at the CDN edge**, for a
    site on Cloudflare, Bunny or CDN77. A figure the site's CDN does not count is `null`, never `0`.
    Answers are cached for a minute per site and window. A preview site on the shared preview address is
    refused with `422` (its zone's traffic is every preview site's).

    This is not the same measurement as `/v1/sites/{siteId}/cdn/statistics`, and the two will not agree.
    That endpoint reports the hosting platform's own edge cache for a site on a managed hosting plan;
    this one reports the CDN zone's. A site may have one, the other, both or neither, and they are
    counted at different edges — collapsing them into one number would invent a figure that is true of
    neither. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        days (int | Unset):  Default: 7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnAnalytics
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        days=days,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 7,
) -> Response[Error | SiteCdnAnalytics]:
    """Read edge traffic for a site's CDN zone.

     Daily requests, bytes, cache hits, threats and unique visitors as counted **at the CDN edge**, for a
    site on Cloudflare, Bunny or CDN77. A figure the site's CDN does not count is `null`, never `0`.
    Answers are cached for a minute per site and window. A preview site on the shared preview address is
    refused with `422` (its zone's traffic is every preview site's).

    This is not the same measurement as `/v1/sites/{siteId}/cdn/statistics`, and the two will not agree.
    That endpoint reports the hosting platform's own edge cache for a site on a managed hosting plan;
    this one reports the CDN zone's. A site may have one, the other, both or neither, and they are
    counted at different edges — collapsing them into one number would invent a figure that is true of
    neither. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        days (int | Unset):  Default: 7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnAnalytics]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        days=days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 7,
) -> Error | SiteCdnAnalytics | None:
    """Read edge traffic for a site's CDN zone.

     Daily requests, bytes, cache hits, threats and unique visitors as counted **at the CDN edge**, for a
    site on Cloudflare, Bunny or CDN77. A figure the site's CDN does not count is `null`, never `0`.
    Answers are cached for a minute per site and window. A preview site on the shared preview address is
    refused with `422` (its zone's traffic is every preview site's).

    This is not the same measurement as `/v1/sites/{siteId}/cdn/statistics`, and the two will not agree.
    That endpoint reports the hosting platform's own edge cache for a site on a managed hosting plan;
    this one reports the CDN zone's. A site may have one, the other, both or neither, and they are
    counted at different edges — collapsing them into one number would invent a figure that is true of
    neither. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        days (int | Unset):  Default: 7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnAnalytics
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            days=days,
        )
    ).parsed
