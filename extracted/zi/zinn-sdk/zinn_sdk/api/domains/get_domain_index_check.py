from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_index_check import DomainIndexCheck
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/{domain_id}/index-check".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DomainIndexCheck | Error | None:
    if response.status_code == 200:
        response_200 = DomainIndexCheck.from_dict(response.json())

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
) -> Response[DomainIndexCheck | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DomainIndexCheck | Error]:
    """Get a domain's search-index status.

     The **cached** search-index reading for this domain — whether Google has the site, and roughly how
    much of it. Included on every Footprint-Free plan.

    This never calls the upstream provider, so it is free to render and poll. Use the run endpoint to
    perform a new check; each check consumes provider allowance.

    `state` distinguishes four cases that must not be conflated: `indexed`, `not_indexed` (the provider
    answered and the search engine has nothing — a real measurement worth acting on), `unknown` (the
    provider could not tell us — an outage on our side, **not** a statement about the site) and
    `never_checked` (nothing has been requested yet). A client that renders `unknown` the same way as
    `not_indexed` will report healthy sites as deindexed during any provider outage.

    `estimated_indexed_pages` is the search engine's own loose upper bound and is **not** an
    authoritative page count — it routinely differs from Search Console by several times. Present it as
    a trend, never as "N pages indexed".

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainIndexCheck | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DomainIndexCheck | Error | None:
    """Get a domain's search-index status.

     The **cached** search-index reading for this domain — whether Google has the site, and roughly how
    much of it. Included on every Footprint-Free plan.

    This never calls the upstream provider, so it is free to render and poll. Use the run endpoint to
    perform a new check; each check consumes provider allowance.

    `state` distinguishes four cases that must not be conflated: `indexed`, `not_indexed` (the provider
    answered and the search engine has nothing — a real measurement worth acting on), `unknown` (the
    provider could not tell us — an outage on our side, **not** a statement about the site) and
    `never_checked` (nothing has been requested yet). A client that renders `unknown` the same way as
    `not_indexed` will report healthy sites as deindexed during any provider outage.

    `estimated_indexed_pages` is the search engine's own loose upper bound and is **not** an
    authoritative page count — it routinely differs from Search Console by several times. Present it as
    a trend, never as "N pages indexed".

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainIndexCheck | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DomainIndexCheck | Error]:
    """Get a domain's search-index status.

     The **cached** search-index reading for this domain — whether Google has the site, and roughly how
    much of it. Included on every Footprint-Free plan.

    This never calls the upstream provider, so it is free to render and poll. Use the run endpoint to
    perform a new check; each check consumes provider allowance.

    `state` distinguishes four cases that must not be conflated: `indexed`, `not_indexed` (the provider
    answered and the search engine has nothing — a real measurement worth acting on), `unknown` (the
    provider could not tell us — an outage on our side, **not** a statement about the site) and
    `never_checked` (nothing has been requested yet). A client that renders `unknown` the same way as
    `not_indexed` will report healthy sites as deindexed during any provider outage.

    `estimated_indexed_pages` is the search engine's own loose upper bound and is **not** an
    authoritative page count — it routinely differs from Search Console by several times. Present it as
    a trend, never as "N pages indexed".

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainIndexCheck | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DomainIndexCheck | Error | None:
    """Get a domain's search-index status.

     The **cached** search-index reading for this domain — whether Google has the site, and roughly how
    much of it. Included on every Footprint-Free plan.

    This never calls the upstream provider, so it is free to render and poll. Use the run endpoint to
    perform a new check; each check consumes provider allowance.

    `state` distinguishes four cases that must not be conflated: `indexed`, `not_indexed` (the provider
    answered and the search engine has nothing — a real measurement worth acting on), `unknown` (the
    provider could not tell us — an outage on our side, **not** a statement about the site) and
    `never_checked` (nothing has been requested yet). A client that renders `unknown` the same way as
    `not_indexed` will report healthy sites as deindexed during any provider outage.

    `estimated_indexed_pages` is the search engine's own loose upper bound and is **not** an
    authoritative page count — it routinely differs from Search Console by several times. Present it as
    a trend, never as "N pages indexed".

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainIndexCheck | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
