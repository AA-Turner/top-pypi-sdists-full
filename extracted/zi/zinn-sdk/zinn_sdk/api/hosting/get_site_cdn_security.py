from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_security import SiteCdnSecurity
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/cdn/security".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCdnSecurity | None:
    if response.status_code == 200:
        response_200 = SiteCdnSecurity.from_dict(response.json())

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
) -> Response[Error | SiteCdnSecurity]:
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
) -> Response[Error | SiteCdnSecurity]:
    """Read a site's CDN security and bot settings.

     How hard the edge is on suspicious traffic, and how it treats AI crawlers: security level, bot fight
    mode, Cloudflare's AI-bot and crawler controls, Always Use HTTPS, automatic HTTPS rewrites,
    opportunistic encryption and the minimum TLS version.

    Separate from `/cdn/settings`, which is about caching and the origin TLS leg, because these are a
    different question with a different blast radius — turning the cache off makes a site slow, while
    `under_attack` puts an interstitial in front of every visitor and `crawler_protection` can remove a
    site from search results. They are also different provider APIs behind different token scopes, so a
    customer's own credential may carry one and not the other.

    A provider with no equivalent vocabulary answers `200` with `supported: false` and defaults, never a
    `404`. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnSecurity]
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
) -> Error | SiteCdnSecurity | None:
    """Read a site's CDN security and bot settings.

     How hard the edge is on suspicious traffic, and how it treats AI crawlers: security level, bot fight
    mode, Cloudflare's AI-bot and crawler controls, Always Use HTTPS, automatic HTTPS rewrites,
    opportunistic encryption and the minimum TLS version.

    Separate from `/cdn/settings`, which is about caching and the origin TLS leg, because these are a
    different question with a different blast radius — turning the cache off makes a site slow, while
    `under_attack` puts an interstitial in front of every visitor and `crawler_protection` can remove a
    site from search results. They are also different provider APIs behind different token scopes, so a
    customer's own credential may carry one and not the other.

    A provider with no equivalent vocabulary answers `200` with `supported: false` and defaults, never a
    `404`. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnSecurity
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteCdnSecurity]:
    """Read a site's CDN security and bot settings.

     How hard the edge is on suspicious traffic, and how it treats AI crawlers: security level, bot fight
    mode, Cloudflare's AI-bot and crawler controls, Always Use HTTPS, automatic HTTPS rewrites,
    opportunistic encryption and the minimum TLS version.

    Separate from `/cdn/settings`, which is about caching and the origin TLS leg, because these are a
    different question with a different blast radius — turning the cache off makes a site slow, while
    `under_attack` puts an interstitial in front of every visitor and `crawler_protection` can remove a
    site from search results. They are also different provider APIs behind different token scopes, so a
    customer's own credential may carry one and not the other.

    A provider with no equivalent vocabulary answers `200` with `supported: false` and defaults, never a
    `404`. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnSecurity]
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
) -> Error | SiteCdnSecurity | None:
    """Read a site's CDN security and bot settings.

     How hard the edge is on suspicious traffic, and how it treats AI crawlers: security level, bot fight
    mode, Cloudflare's AI-bot and crawler controls, Always Use HTTPS, automatic HTTPS rewrites,
    opportunistic encryption and the minimum TLS version.

    Separate from `/cdn/settings`, which is about caching and the origin TLS leg, because these are a
    different question with a different blast radius — turning the cache off makes a site slow, while
    `under_attack` puts an interstitial in front of every visitor and `crawler_protection` can remove a
    site from search results. They are also different provider APIs behind different token scopes, so a
    customer's own credential may carry one and not the other.

    A provider with no equivalent vocabulary answers `200` with `supported: false` and defaults, never a
    `404`. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnSecurity
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
