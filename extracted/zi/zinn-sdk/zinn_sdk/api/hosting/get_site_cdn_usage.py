from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_usage import SiteCdnUsage
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/cdn/usage".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteCdnUsage | None:
    if response.status_code == 200:
        response_200 = SiteCdnUsage.from_dict(response.json())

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
) -> Response[Error | SiteCdnUsage]:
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
) -> Response[Error | SiteCdnUsage]:
    """This month's CDN allowance on a pool CDN, and how much of it the site has used.

     Every site served by one of our pooled CDNs includes a monthly CDN allowance (the provider's cost of
    serving it, `cap_micros`, $0.25 by default, plus the site's active monthly bandwidth packs, each
    lifting it by the pack's GB at the vendor's per-GB rate, and any confirmed top-ups bought this month
    before top-ups were retired). The customer is warned at `warn_low_pct` and `warn_high_pct`; at 100%
    the site's CDN is paused (`status: paused`) until the month ends or a bandwidth pack is added. A
    site on an unmetered CDN reads `metered: false` and `status: unmetered` (included, no cap). `tiers`
    lists the retired one-off top-ups for older clients only: they are no longer sold (see
    `createSiteCdnUsageTopUp`). Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnUsage]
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
) -> Error | SiteCdnUsage | None:
    """This month's CDN allowance on a pool CDN, and how much of it the site has used.

     Every site served by one of our pooled CDNs includes a monthly CDN allowance (the provider's cost of
    serving it, `cap_micros`, $0.25 by default, plus the site's active monthly bandwidth packs, each
    lifting it by the pack's GB at the vendor's per-GB rate, and any confirmed top-ups bought this month
    before top-ups were retired). The customer is warned at `warn_low_pct` and `warn_high_pct`; at 100%
    the site's CDN is paused (`status: paused`) until the month ends or a bandwidth pack is added. A
    site on an unmetered CDN reads `metered: false` and `status: unmetered` (included, no cap). `tiers`
    lists the retired one-off top-ups for older clients only: they are no longer sold (see
    `createSiteCdnUsageTopUp`). Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnUsage
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteCdnUsage]:
    """This month's CDN allowance on a pool CDN, and how much of it the site has used.

     Every site served by one of our pooled CDNs includes a monthly CDN allowance (the provider's cost of
    serving it, `cap_micros`, $0.25 by default, plus the site's active monthly bandwidth packs, each
    lifting it by the pack's GB at the vendor's per-GB rate, and any confirmed top-ups bought this month
    before top-ups were retired). The customer is warned at `warn_low_pct` and `warn_high_pct`; at 100%
    the site's CDN is paused (`status: paused`) until the month ends or a bandwidth pack is added. A
    site on an unmetered CDN reads `metered: false` and `status: unmetered` (included, no cap). `tiers`
    lists the retired one-off top-ups for older clients only: they are no longer sold (see
    `createSiteCdnUsageTopUp`). Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnUsage]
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
) -> Error | SiteCdnUsage | None:
    """This month's CDN allowance on a pool CDN, and how much of it the site has used.

     Every site served by one of our pooled CDNs includes a monthly CDN allowance (the provider's cost of
    serving it, `cap_micros`, $0.25 by default, plus the site's active monthly bandwidth packs, each
    lifting it by the pack's GB at the vendor's per-GB rate, and any confirmed top-ups bought this month
    before top-ups were retired). The customer is warned at `warn_low_pct` and `warn_high_pct`; at 100%
    the site's CDN is paused (`status: paused`) until the month ends or a bandwidth pack is added. A
    site on an unmetered CDN reads `metered: false` and `status: unmetered` (included, no cap). `tiers`
    lists the retired one-off top-ups for older clients only: they are no longer sold (see
    `createSiteCdnUsageTopUp`). Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnUsage
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
