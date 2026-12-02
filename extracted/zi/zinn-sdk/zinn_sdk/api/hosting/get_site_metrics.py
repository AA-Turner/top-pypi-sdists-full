from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_metrics import SiteMetrics
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/metrics".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteMetrics | None:
    if response.status_code == 200:
        response_200 = SiteMetrics.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteMetrics]:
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
) -> Response[Error | SiteMetrics]:
    """Get a site's current usage metrics.

     Point-in-time usage for the Overview panel — disk, bandwidth, visits, the PHP version, the TLS
    state, and a short daily bandwidth series for the usage chart. RLS-scoped to a site the caller can
    view (`sites.view`); an out-of-scope or unknown id is a `404`, exactly like `getSite`.

    **Collection is asynchronous.** Metrics are gathered off the request path (a scheduled pull from the
    site's fleet worker into a cached store — never a live per-request driver call, CLAUDE.md §2.16) and
    read back here. Until a sample has been collected — a freshly-provisioned or suspended site, or a
    site on a worker not yet reporting — `available` is `false`, `collected_at` is `null` and the usage
    counters are `null`; the shape is stable so the client renders "usage not yet available" without a
    contract change once the collector populates it.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMetrics]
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
) -> Error | SiteMetrics | None:
    """Get a site's current usage metrics.

     Point-in-time usage for the Overview panel — disk, bandwidth, visits, the PHP version, the TLS
    state, and a short daily bandwidth series for the usage chart. RLS-scoped to a site the caller can
    view (`sites.view`); an out-of-scope or unknown id is a `404`, exactly like `getSite`.

    **Collection is asynchronous.** Metrics are gathered off the request path (a scheduled pull from the
    site's fleet worker into a cached store — never a live per-request driver call, CLAUDE.md §2.16) and
    read back here. Until a sample has been collected — a freshly-provisioned or suspended site, or a
    site on a worker not yet reporting — `available` is `false`, `collected_at` is `null` and the usage
    counters are `null`; the shape is stable so the client renders "usage not yet available" without a
    contract change once the collector populates it.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMetrics
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteMetrics]:
    """Get a site's current usage metrics.

     Point-in-time usage for the Overview panel — disk, bandwidth, visits, the PHP version, the TLS
    state, and a short daily bandwidth series for the usage chart. RLS-scoped to a site the caller can
    view (`sites.view`); an out-of-scope or unknown id is a `404`, exactly like `getSite`.

    **Collection is asynchronous.** Metrics are gathered off the request path (a scheduled pull from the
    site's fleet worker into a cached store — never a live per-request driver call, CLAUDE.md §2.16) and
    read back here. Until a sample has been collected — a freshly-provisioned or suspended site, or a
    site on a worker not yet reporting — `available` is `false`, `collected_at` is `null` and the usage
    counters are `null`; the shape is stable so the client renders "usage not yet available" without a
    contract change once the collector populates it.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMetrics]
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
) -> Error | SiteMetrics | None:
    """Get a site's current usage metrics.

     Point-in-time usage for the Overview panel — disk, bandwidth, visits, the PHP version, the TLS
    state, and a short daily bandwidth series for the usage chart. RLS-scoped to a site the caller can
    view (`sites.view`); an out-of-scope or unknown id is a `404`, exactly like `getSite`.

    **Collection is asynchronous.** Metrics are gathered off the request path (a scheduled pull from the
    site's fleet worker into a cached store — never a live per-request driver call, CLAUDE.md §2.16) and
    read back here. Until a sample has been collected — a freshly-provisioned or suspended site, or a
    site on a worker not yet reporting — `available` is `false`, `collected_at` is `null` and the usage
    counters are `null`; the shape is stable so the client renders "usage not yet available" without a
    contract change once the collector populates it.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMetrics
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
