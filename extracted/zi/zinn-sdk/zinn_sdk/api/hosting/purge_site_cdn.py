from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.purge_site_cdn_body import PurgeSiteCdnBody
from ...models.site_cache_purge_result import SiteCachePurgeResult
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: PurgeSiteCdnBody | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/cdn/purge".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCachePurgeResult | None:
    if response.status_code == 202:
        response_202 = SiteCachePurgeResult.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteCachePurgeResult]:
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
    body: PurgeSiteCdnBody | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteCachePurgeResult]:
    """Purge a site's CDN cache.

     With no body (or `{}`), purges everything this site serves. With `urls`, purges only those URLs (at
    most 30), each of which must be on the site's own domain or one of its subdomains. The zone is
    always resolved from the site row, never the body, because on a pooled CDN account a zone resolves
    by name alone and an unchecked purge could clear a different tenant's cache. Any key other than
    `urls` (for example `domain` or `zone`), a URL on another host, a non-http(s) URL, an empty list or
    more than 30 URLs is a `422`, not a silently ignored field.

    ⛔ **A URL purge is never widened into a full purge** (P6e-019). Every CDN network we drive purges
    only the named objects; a network whose driver cannot purge by URL answers `422` with
    `refusal.edge.urlPurgeUnsupported` (`details[0].code` `URL_PURGE_UNSUPPORTED`) before any vendor
    call, and nothing is purged. Send no body to clear everything instead.

    ⛔ **A prefix purge is never widened either** (P6e-018): CloudFront, Cloudflare and Bunny clear only
    the objects under `prefix`; any other network answers `422` `refusal.edge.prefixPurgeUnsupported`
    (`details[0].code` `PREFIX_PURGE_UNSUPPORTED`) before any vendor call. Only `urls` or `prefix` may
    be sent, never both.

    A site whose hostname is under a domain we run (a preview address) is proxied by our platform zone,
    whatever its CDN row says, so it is purged BY HOSTNAME there (or only the URLs given), never the
    shared zone whole. A site served through none of our edges is a `404`, answered before any vendor
    call. `Idempotency-Key` is accepted and requires no de-duplication here: purging a zone twice has
    the same effect as purging it once. Requires `sites.cache.purge`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (PurgeSiteCdnBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCachePurgeResult]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PurgeSiteCdnBody | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteCachePurgeResult | None:
    """Purge a site's CDN cache.

     With no body (or `{}`), purges everything this site serves. With `urls`, purges only those URLs (at
    most 30), each of which must be on the site's own domain or one of its subdomains. The zone is
    always resolved from the site row, never the body, because on a pooled CDN account a zone resolves
    by name alone and an unchecked purge could clear a different tenant's cache. Any key other than
    `urls` (for example `domain` or `zone`), a URL on another host, a non-http(s) URL, an empty list or
    more than 30 URLs is a `422`, not a silently ignored field.

    ⛔ **A URL purge is never widened into a full purge** (P6e-019). Every CDN network we drive purges
    only the named objects; a network whose driver cannot purge by URL answers `422` with
    `refusal.edge.urlPurgeUnsupported` (`details[0].code` `URL_PURGE_UNSUPPORTED`) before any vendor
    call, and nothing is purged. Send no body to clear everything instead.

    ⛔ **A prefix purge is never widened either** (P6e-018): CloudFront, Cloudflare and Bunny clear only
    the objects under `prefix`; any other network answers `422` `refusal.edge.prefixPurgeUnsupported`
    (`details[0].code` `PREFIX_PURGE_UNSUPPORTED`) before any vendor call. Only `urls` or `prefix` may
    be sent, never both.

    A site whose hostname is under a domain we run (a preview address) is proxied by our platform zone,
    whatever its CDN row says, so it is purged BY HOSTNAME there (or only the URLs given), never the
    shared zone whole. A site served through none of our edges is a `404`, answered before any vendor
    call. `Idempotency-Key` is accepted and requires no de-duplication here: purging a zone twice has
    the same effect as purging it once. Requires `sites.cache.purge`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (PurgeSiteCdnBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCachePurgeResult
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PurgeSiteCdnBody | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteCachePurgeResult]:
    """Purge a site's CDN cache.

     With no body (or `{}`), purges everything this site serves. With `urls`, purges only those URLs (at
    most 30), each of which must be on the site's own domain or one of its subdomains. The zone is
    always resolved from the site row, never the body, because on a pooled CDN account a zone resolves
    by name alone and an unchecked purge could clear a different tenant's cache. Any key other than
    `urls` (for example `domain` or `zone`), a URL on another host, a non-http(s) URL, an empty list or
    more than 30 URLs is a `422`, not a silently ignored field.

    ⛔ **A URL purge is never widened into a full purge** (P6e-019). Every CDN network we drive purges
    only the named objects; a network whose driver cannot purge by URL answers `422` with
    `refusal.edge.urlPurgeUnsupported` (`details[0].code` `URL_PURGE_UNSUPPORTED`) before any vendor
    call, and nothing is purged. Send no body to clear everything instead.

    ⛔ **A prefix purge is never widened either** (P6e-018): CloudFront, Cloudflare and Bunny clear only
    the objects under `prefix`; any other network answers `422` `refusal.edge.prefixPurgeUnsupported`
    (`details[0].code` `PREFIX_PURGE_UNSUPPORTED`) before any vendor call. Only `urls` or `prefix` may
    be sent, never both.

    A site whose hostname is under a domain we run (a preview address) is proxied by our platform zone,
    whatever its CDN row says, so it is purged BY HOSTNAME there (or only the URLs given), never the
    shared zone whole. A site served through none of our edges is a `404`, answered before any vendor
    call. `Idempotency-Key` is accepted and requires no de-duplication here: purging a zone twice has
    the same effect as purging it once. Requires `sites.cache.purge`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (PurgeSiteCdnBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCachePurgeResult]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PurgeSiteCdnBody | Unset = UNSET,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteCachePurgeResult | None:
    """Purge a site's CDN cache.

     With no body (or `{}`), purges everything this site serves. With `urls`, purges only those URLs (at
    most 30), each of which must be on the site's own domain or one of its subdomains. The zone is
    always resolved from the site row, never the body, because on a pooled CDN account a zone resolves
    by name alone and an unchecked purge could clear a different tenant's cache. Any key other than
    `urls` (for example `domain` or `zone`), a URL on another host, a non-http(s) URL, an empty list or
    more than 30 URLs is a `422`, not a silently ignored field.

    ⛔ **A URL purge is never widened into a full purge** (P6e-019). Every CDN network we drive purges
    only the named objects; a network whose driver cannot purge by URL answers `422` with
    `refusal.edge.urlPurgeUnsupported` (`details[0].code` `URL_PURGE_UNSUPPORTED`) before any vendor
    call, and nothing is purged. Send no body to clear everything instead.

    ⛔ **A prefix purge is never widened either** (P6e-018): CloudFront, Cloudflare and Bunny clear only
    the objects under `prefix`; any other network answers `422` `refusal.edge.prefixPurgeUnsupported`
    (`details[0].code` `PREFIX_PURGE_UNSUPPORTED`) before any vendor call. Only `urls` or `prefix` may
    be sent, never both.

    A site whose hostname is under a domain we run (a preview address) is proxied by our platform zone,
    whatever its CDN row says, so it is purged BY HOSTNAME there (or only the URLs given), never the
    shared zone whole. A site served through none of our edges is a `404`, answered before any vendor
    call. `Idempotency-Key` is accepted and requires no de-duplication here: purging a zone twice has
    the same effect as purging it once. Requires `sites.cache.purge`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (PurgeSiteCdnBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCachePurgeResult
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
