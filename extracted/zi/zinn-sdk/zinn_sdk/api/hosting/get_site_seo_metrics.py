from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_seo_metrics import DomainSeoMetrics
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/seo-metrics".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DomainSeoMetrics | Error | None:
    if response.status_code == 200:
        response_200 = DomainSeoMetrics.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DomainSeoMetrics | Error]:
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
) -> Response[DomainSeoMetrics | Error]:
    """A hosted site's SEO authority metrics.

     The cached authority reading for this site's primary domain, in the same shape as the domain
    endpoint — it is the same underlying reading, reached from the site.

    Kept fresh by a monthly platform sweep rather than by a per-site refresh button: refreshing every
    site on demand across a large estate is an unbounded cost. To get today's figure for one specific
    name, use the domain research tool, where the spend is metered against your own allowance.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSeoMetrics | Error]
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
) -> DomainSeoMetrics | Error | None:
    """A hosted site's SEO authority metrics.

     The cached authority reading for this site's primary domain, in the same shape as the domain
    endpoint — it is the same underlying reading, reached from the site.

    Kept fresh by a monthly platform sweep rather than by a per-site refresh button: refreshing every
    site on demand across a large estate is an unbounded cost. To get today's figure for one specific
    name, use the domain research tool, where the spend is metered against your own allowance.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainSeoMetrics | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DomainSeoMetrics | Error]:
    """A hosted site's SEO authority metrics.

     The cached authority reading for this site's primary domain, in the same shape as the domain
    endpoint — it is the same underlying reading, reached from the site.

    Kept fresh by a monthly platform sweep rather than by a per-site refresh button: refreshing every
    site on demand across a large estate is an unbounded cost. To get today's figure for one specific
    name, use the domain research tool, where the spend is metered against your own allowance.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSeoMetrics | Error]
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
) -> DomainSeoMetrics | Error | None:
    """A hosted site's SEO authority metrics.

     The cached authority reading for this site's primary domain, in the same shape as the domain
    endpoint — it is the same underlying reading, reached from the site.

    Kept fresh by a monthly platform sweep rather than by a per-site refresh button: refreshing every
    site on demand across a large estate is an unbounded cost. To get today's figure for one specific
    name, use the domain research tool, where the spend is metered against your own allowance.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainSeoMetrics | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
