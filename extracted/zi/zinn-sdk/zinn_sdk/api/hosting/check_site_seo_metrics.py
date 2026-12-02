from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_check_result import DomainCheckResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/seo-metrics/check".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DomainCheckResult | Error | None:
    if response.status_code == 200:
        response_200 = DomainCheckResult.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[DomainCheckResult | Error]:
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
) -> Response[DomainCheckResult | Error]:
    """Run an on-demand authority check for a hosted site.

     Fetch this site's authority metrics now, against the customer's own metered daily allowance, and
    store the reading so it joins the site's history.

    ⭐ **A fresh stored reading is returned WITHOUT spending anything.** If the site was measured within
    the caching window the response comes back with `spent_lookup: false` and neither the daily
    allowance nor the provider is touched — which is what lets the Domains screen and the site panel
    share one purchase rather than buying the answer twice.

    ⛔ There is no `force`. The fleet sweep owns a hosted site's cadence; a flag that spent a unit
    however recently we measured would be a button whose whole purpose is to overpay. A customer who
    genuinely wants to re-ask uses `POST /v1/domains/check`.

    Requires the `majestic_metrics` entitlement, on the site's own plan or the org's. An account that is
    suspended or has no active subscription is refused before anything is spent (`403`), and its
    existing readings stay on screen.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainCheckResult | Error]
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
) -> DomainCheckResult | Error | None:
    """Run an on-demand authority check for a hosted site.

     Fetch this site's authority metrics now, against the customer's own metered daily allowance, and
    store the reading so it joins the site's history.

    ⭐ **A fresh stored reading is returned WITHOUT spending anything.** If the site was measured within
    the caching window the response comes back with `spent_lookup: false` and neither the daily
    allowance nor the provider is touched — which is what lets the Domains screen and the site panel
    share one purchase rather than buying the answer twice.

    ⛔ There is no `force`. The fleet sweep owns a hosted site's cadence; a flag that spent a unit
    however recently we measured would be a button whose whole purpose is to overpay. A customer who
    genuinely wants to re-ask uses `POST /v1/domains/check`.

    Requires the `majestic_metrics` entitlement, on the site's own plan or the org's. An account that is
    suspended or has no active subscription is refused before anything is spent (`403`), and its
    existing readings stay on screen.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainCheckResult | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DomainCheckResult | Error]:
    """Run an on-demand authority check for a hosted site.

     Fetch this site's authority metrics now, against the customer's own metered daily allowance, and
    store the reading so it joins the site's history.

    ⭐ **A fresh stored reading is returned WITHOUT spending anything.** If the site was measured within
    the caching window the response comes back with `spent_lookup: false` and neither the daily
    allowance nor the provider is touched — which is what lets the Domains screen and the site panel
    share one purchase rather than buying the answer twice.

    ⛔ There is no `force`. The fleet sweep owns a hosted site's cadence; a flag that spent a unit
    however recently we measured would be a button whose whole purpose is to overpay. A customer who
    genuinely wants to re-ask uses `POST /v1/domains/check`.

    Requires the `majestic_metrics` entitlement, on the site's own plan or the org's. An account that is
    suspended or has no active subscription is refused before anything is spent (`403`), and its
    existing readings stay on screen.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainCheckResult | Error]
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
) -> DomainCheckResult | Error | None:
    """Run an on-demand authority check for a hosted site.

     Fetch this site's authority metrics now, against the customer's own metered daily allowance, and
    store the reading so it joins the site's history.

    ⭐ **A fresh stored reading is returned WITHOUT spending anything.** If the site was measured within
    the caching window the response comes back with `spent_lookup: false` and neither the daily
    allowance nor the provider is touched — which is what lets the Domains screen and the site panel
    share one purchase rather than buying the answer twice.

    ⛔ There is no `force`. The fleet sweep owns a hosted site's cadence; a flag that spent a unit
    however recently we measured would be a button whose whole purpose is to overpay. A customer who
    genuinely wants to re-ask uses `POST /v1/domains/check`.

    Requires the `majestic_metrics` entitlement, on the site's own plan or the org's. An account that is
    suspended or has no active subscription is refused before anything is spent (`403`), and its
    existing readings stay on screen.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainCheckResult | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
