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
        "url": "/v1/admin/sites/{site_id}/cdn/security".format(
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
    """A site's CDN security and bot settings, for any site (staff).

     The same resource the customer's CDN card reads, for any site on the platform — including one on a
    customer's own Cloudflare account. It shares the customer endpoint's driver lookup and payload, so
    the two consoles cannot disagree about what a zone is set to.

    The values are read live from the provider, never from a stored copy. A field the site's credential
    could not read comes back listed in `unreadable` and must be rendered as unknown rather than as its
    default — on this estate the pooled tokens loaded from the V1 estate do not carry Bot Management, so
    that is the common case rather than an edge case.

    A provider with no equivalent vocabulary answers `200` with `supported: false`. Requires staff +
    `sites.view`.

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
    """A site's CDN security and bot settings, for any site (staff).

     The same resource the customer's CDN card reads, for any site on the platform — including one on a
    customer's own Cloudflare account. It shares the customer endpoint's driver lookup and payload, so
    the two consoles cannot disagree about what a zone is set to.

    The values are read live from the provider, never from a stored copy. A field the site's credential
    could not read comes back listed in `unreadable` and must be rendered as unknown rather than as its
    default — on this estate the pooled tokens loaded from the V1 estate do not carry Bot Management, so
    that is the common case rather than an edge case.

    A provider with no equivalent vocabulary answers `200` with `supported: false`. Requires staff +
    `sites.view`.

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
    """A site's CDN security and bot settings, for any site (staff).

     The same resource the customer's CDN card reads, for any site on the platform — including one on a
    customer's own Cloudflare account. It shares the customer endpoint's driver lookup and payload, so
    the two consoles cannot disagree about what a zone is set to.

    The values are read live from the provider, never from a stored copy. A field the site's credential
    could not read comes back listed in `unreadable` and must be rendered as unknown rather than as its
    default — on this estate the pooled tokens loaded from the V1 estate do not carry Bot Management, so
    that is the common case rather than an edge case.

    A provider with no equivalent vocabulary answers `200` with `supported: false`. Requires staff +
    `sites.view`.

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
    """A site's CDN security and bot settings, for any site (staff).

     The same resource the customer's CDN card reads, for any site on the platform — including one on a
    customer's own Cloudflare account. It shares the customer endpoint's driver lookup and payload, so
    the two consoles cannot disagree about what a zone is set to.

    The values are read live from the provider, never from a stored copy. A field the site's credential
    could not read comes back listed in `unreadable` and must be rendered as unknown rather than as its
    default — on this estate the pooled tokens loaded from the V1 estate do not carry Bot Management, so
    that is the common case rather than an edge case.

    A provider with no equivalent vocabulary answers `200` with `supported: false`. Requires staff +
    `sites.view`.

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
