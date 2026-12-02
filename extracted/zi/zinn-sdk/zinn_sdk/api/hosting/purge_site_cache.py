from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.purge_site_cache_request import PurgeSiteCacheRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: PurgeSiteCacheRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/cache/purge".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 202:
        response_202 = cast(Any, None)
        return response_202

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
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
    body: PurgeSiteCacheRequest | Unset = UNSET,
) -> Response[Any | Error]:
    """Clear a site's server-side cache.

     Drops what the hosting platform has cached for the site — everything, or one path. With a `path`,
    the server caches are still cleared whole (the object cache is not keyed by URL) and the CDN purge
    is narrowed to that one address on each of the site's hostnames (P6e-019; the path used to be
    accepted and the whole zone purged). A CDN network that cannot purge one address is a `422` with
    `refusal.edge.urlPurgeUnsupported`, never a silent full purge. `202` and no body rather than `200`:
    the platform acknowledges the purge and the edge drops the object afterwards, so claiming "done"
    would be a promise about a moment we never observed. The client re-reads the cache resource, whose
    cacheability report is stale the instant a purge lands.

    ⛔ Gated on `sites.cache.purge`, which this platform already minted for exactly this, and
    deliberately **not** on `sites.panel_access`: clearing a cache destroys nothing, *"my change isn't
    showing"* is the most common thing a customer or a support agent needs to do, and softer is correct
    here. `sites.view` is required alongside it, as everywhere on this surface.

    On our own fleet it clears, in order, the site's object cache (Redis, by the site's key prefix), its
    LiteSpeed page cache and its CDN zone. ⭐ **Both server caches are cleared WITHOUT loading
    WordPress**, so the purge works on a site whose plugins crash — the site a customer is most likely
    to be rescuing. The page cache is purged at the server by this site's own LiteSpeed Cache tag (never
    the whole server's cache); the plugin's own purge also runs when the site loads. A purge that
    cleared nothing (the page cache exists and neither path reached it) is a `422`, never a `202`.

    `404` for a site that is not on our own fleet, or one that is not the caller's; `422` when the purge
    could not be completed.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PurgeSiteCacheRequest | Unset): An empty or absent `path` means "everything", which
            is the common case.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PurgeSiteCacheRequest | Unset = UNSET,
) -> Any | Error | None:
    """Clear a site's server-side cache.

     Drops what the hosting platform has cached for the site — everything, or one path. With a `path`,
    the server caches are still cleared whole (the object cache is not keyed by URL) and the CDN purge
    is narrowed to that one address on each of the site's hostnames (P6e-019; the path used to be
    accepted and the whole zone purged). A CDN network that cannot purge one address is a `422` with
    `refusal.edge.urlPurgeUnsupported`, never a silent full purge. `202` and no body rather than `200`:
    the platform acknowledges the purge and the edge drops the object afterwards, so claiming "done"
    would be a promise about a moment we never observed. The client re-reads the cache resource, whose
    cacheability report is stale the instant a purge lands.

    ⛔ Gated on `sites.cache.purge`, which this platform already minted for exactly this, and
    deliberately **not** on `sites.panel_access`: clearing a cache destroys nothing, *"my change isn't
    showing"* is the most common thing a customer or a support agent needs to do, and softer is correct
    here. `sites.view` is required alongside it, as everywhere on this surface.

    On our own fleet it clears, in order, the site's object cache (Redis, by the site's key prefix), its
    LiteSpeed page cache and its CDN zone. ⭐ **Both server caches are cleared WITHOUT loading
    WordPress**, so the purge works on a site whose plugins crash — the site a customer is most likely
    to be rescuing. The page cache is purged at the server by this site's own LiteSpeed Cache tag (never
    the whole server's cache); the plugin's own purge also runs when the site loads. A purge that
    cleared nothing (the page cache exists and neither path reached it) is a `422`, never a `202`.

    `404` for a site that is not on our own fleet, or one that is not the caller's; `422` when the purge
    could not be completed.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PurgeSiteCacheRequest | Unset): An empty or absent `path` means "everything", which
            is the common case.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PurgeSiteCacheRequest | Unset = UNSET,
) -> Response[Any | Error]:
    """Clear a site's server-side cache.

     Drops what the hosting platform has cached for the site — everything, or one path. With a `path`,
    the server caches are still cleared whole (the object cache is not keyed by URL) and the CDN purge
    is narrowed to that one address on each of the site's hostnames (P6e-019; the path used to be
    accepted and the whole zone purged). A CDN network that cannot purge one address is a `422` with
    `refusal.edge.urlPurgeUnsupported`, never a silent full purge. `202` and no body rather than `200`:
    the platform acknowledges the purge and the edge drops the object afterwards, so claiming "done"
    would be a promise about a moment we never observed. The client re-reads the cache resource, whose
    cacheability report is stale the instant a purge lands.

    ⛔ Gated on `sites.cache.purge`, which this platform already minted for exactly this, and
    deliberately **not** on `sites.panel_access`: clearing a cache destroys nothing, *"my change isn't
    showing"* is the most common thing a customer or a support agent needs to do, and softer is correct
    here. `sites.view` is required alongside it, as everywhere on this surface.

    On our own fleet it clears, in order, the site's object cache (Redis, by the site's key prefix), its
    LiteSpeed page cache and its CDN zone. ⭐ **Both server caches are cleared WITHOUT loading
    WordPress**, so the purge works on a site whose plugins crash — the site a customer is most likely
    to be rescuing. The page cache is purged at the server by this site's own LiteSpeed Cache tag (never
    the whole server's cache); the plugin's own purge also runs when the site loads. A purge that
    cleared nothing (the page cache exists and neither path reached it) is a `422`, never a `202`.

    `404` for a site that is not on our own fleet, or one that is not the caller's; `422` when the purge
    could not be completed.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PurgeSiteCacheRequest | Unset): An empty or absent `path` means "everything", which
            is the common case.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PurgeSiteCacheRequest | Unset = UNSET,
) -> Any | Error | None:
    """Clear a site's server-side cache.

     Drops what the hosting platform has cached for the site — everything, or one path. With a `path`,
    the server caches are still cleared whole (the object cache is not keyed by URL) and the CDN purge
    is narrowed to that one address on each of the site's hostnames (P6e-019; the path used to be
    accepted and the whole zone purged). A CDN network that cannot purge one address is a `422` with
    `refusal.edge.urlPurgeUnsupported`, never a silent full purge. `202` and no body rather than `200`:
    the platform acknowledges the purge and the edge drops the object afterwards, so claiming "done"
    would be a promise about a moment we never observed. The client re-reads the cache resource, whose
    cacheability report is stale the instant a purge lands.

    ⛔ Gated on `sites.cache.purge`, which this platform already minted for exactly this, and
    deliberately **not** on `sites.panel_access`: clearing a cache destroys nothing, *"my change isn't
    showing"* is the most common thing a customer or a support agent needs to do, and softer is correct
    here. `sites.view` is required alongside it, as everywhere on this surface.

    On our own fleet it clears, in order, the site's object cache (Redis, by the site's key prefix), its
    LiteSpeed page cache and its CDN zone. ⭐ **Both server caches are cleared WITHOUT loading
    WordPress**, so the purge works on a site whose plugins crash — the site a customer is most likely
    to be rescuing. The page cache is purged at the server by this site's own LiteSpeed Cache tag (never
    the whole server's cache); the plugin's own purge also runs when the site loads. A purge that
    cleared nothing (the page cache exists and neither path reached it) is a `422`, never a `202`.

    `404` for a site that is not on our own fleet, or one that is not the caller's; `422` when the purge
    could not be completed.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PurgeSiteCacheRequest | Unset): An empty or absent `path` means "everything", which
            is the common case.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
