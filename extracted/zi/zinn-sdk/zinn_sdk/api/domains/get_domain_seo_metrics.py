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
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/{domain_id}/seo-metrics".format(
            domain_id=quote(str(domain_id), safe=""),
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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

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
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DomainSeoMetrics | Error]:
    """Get a domain's SEO authority metrics.

     The **cached** authority reading for this domain — Trust Flow, Citation Flow, referring domains and
    backlinks. Included on every Footprint-Free plan.

    This never calls the upstream provider, so it is free to render and poll. Use the refresh endpoint
    to fetch a new reading; each refresh consumes provider allowance.

    `state` distinguishes three cases that must not be conflated: `measured` (numbers, which may
    legitimately be zero), `not_in_index` (the provider answered and has never seen this domain), and
    `never_fetched` (nothing has been requested yet). Individual metrics are nullable — `null` means the
    provider did not supply that figure, `0` means it measured zero.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSeoMetrics | Error]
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
) -> DomainSeoMetrics | Error | None:
    """Get a domain's SEO authority metrics.

     The **cached** authority reading for this domain — Trust Flow, Citation Flow, referring domains and
    backlinks. Included on every Footprint-Free plan.

    This never calls the upstream provider, so it is free to render and poll. Use the refresh endpoint
    to fetch a new reading; each refresh consumes provider allowance.

    `state` distinguishes three cases that must not be conflated: `measured` (numbers, which may
    legitimately be zero), `not_in_index` (the provider answered and has never seen this domain), and
    `never_fetched` (nothing has been requested yet). Individual metrics are nullable — `null` means the
    provider did not supply that figure, `0` means it measured zero.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainSeoMetrics | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DomainSeoMetrics | Error]:
    """Get a domain's SEO authority metrics.

     The **cached** authority reading for this domain — Trust Flow, Citation Flow, referring domains and
    backlinks. Included on every Footprint-Free plan.

    This never calls the upstream provider, so it is free to render and poll. Use the refresh endpoint
    to fetch a new reading; each refresh consumes provider allowance.

    `state` distinguishes three cases that must not be conflated: `measured` (numbers, which may
    legitimately be zero), `not_in_index` (the provider answered and has never seen this domain), and
    `never_fetched` (nothing has been requested yet). Individual metrics are nullable — `null` means the
    provider did not supply that figure, `0` means it measured zero.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSeoMetrics | Error]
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
) -> DomainSeoMetrics | Error | None:
    """Get a domain's SEO authority metrics.

     The **cached** authority reading for this domain — Trust Flow, Citation Flow, referring domains and
    backlinks. Included on every Footprint-Free plan.

    This never calls the upstream provider, so it is free to render and poll. Use the refresh endpoint
    to fetch a new reading; each refresh consumes provider allowance.

    `state` distinguishes three cases that must not be conflated: `measured` (numbers, which may
    legitimately be zero), `not_in_index` (the provider answered and has never seen this domain), and
    `never_fetched` (nothing has been requested yet). Individual metrics are nullable — `null` means the
    provider did not supply that figure, `0` means it measured zero.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainSeoMetrics | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
