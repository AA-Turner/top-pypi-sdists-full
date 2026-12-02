from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_performance import SitePerformance
from ...models.site_performance_update import SitePerformanceUpdate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: SitePerformanceUpdate,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/performance".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SitePerformance | None:
    if response.status_code == 200:
        response_200 = SitePerformance.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SitePerformance]:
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
    body: SitePerformanceUpdate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SitePerformance]:
    """Update a site's caching and acceleration settings.

     Merge semantics: every field is optional and only the fields present are applied, so toggling one
    setting never resets the others. Selecting the `premium` AccelerateWP tier starts the trial and
    requires a payment method on file, returning `PAYMENT_METHOD_REQUIRED` otherwise. While Premium is
    not on sale (`accelerate_wp.premium_available: false`) it answers `409
    ACCELERATE_WP_PREMIUM_UNAVAILABLE` before any billing check. Returns the complete updated resource.
    Requires `hosting.performance.manage`, and additionally `billing.payment.manage` when changing the
    AccelerateWP tier.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SitePerformanceUpdate): Merge semantics — send only what changed. An absent field is
            left alone, never reset, so switching on AccelerateWP cannot silently disable LSCache.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePerformance]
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
    body: SitePerformanceUpdate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SitePerformance | None:
    """Update a site's caching and acceleration settings.

     Merge semantics: every field is optional and only the fields present are applied, so toggling one
    setting never resets the others. Selecting the `premium` AccelerateWP tier starts the trial and
    requires a payment method on file, returning `PAYMENT_METHOD_REQUIRED` otherwise. While Premium is
    not on sale (`accelerate_wp.premium_available: false`) it answers `409
    ACCELERATE_WP_PREMIUM_UNAVAILABLE` before any billing check. Returns the complete updated resource.
    Requires `hosting.performance.manage`, and additionally `billing.payment.manage` when changing the
    AccelerateWP tier.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SitePerformanceUpdate): Merge semantics — send only what changed. An absent field is
            left alone, never reset, so switching on AccelerateWP cannot silently disable LSCache.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePerformance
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
    body: SitePerformanceUpdate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SitePerformance]:
    """Update a site's caching and acceleration settings.

     Merge semantics: every field is optional and only the fields present are applied, so toggling one
    setting never resets the others. Selecting the `premium` AccelerateWP tier starts the trial and
    requires a payment method on file, returning `PAYMENT_METHOD_REQUIRED` otherwise. While Premium is
    not on sale (`accelerate_wp.premium_available: false`) it answers `409
    ACCELERATE_WP_PREMIUM_UNAVAILABLE` before any billing check. Returns the complete updated resource.
    Requires `hosting.performance.manage`, and additionally `billing.payment.manage` when changing the
    AccelerateWP tier.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SitePerformanceUpdate): Merge semantics — send only what changed. An absent field is
            left alone, never reset, so switching on AccelerateWP cannot silently disable LSCache.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePerformance]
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
    body: SitePerformanceUpdate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SitePerformance | None:
    """Update a site's caching and acceleration settings.

     Merge semantics: every field is optional and only the fields present are applied, so toggling one
    setting never resets the others. Selecting the `premium` AccelerateWP tier starts the trial and
    requires a payment method on file, returning `PAYMENT_METHOD_REQUIRED` otherwise. While Premium is
    not on sale (`accelerate_wp.premium_available: false`) it answers `409
    ACCELERATE_WP_PREMIUM_UNAVAILABLE` before any billing check. Returns the complete updated resource.
    Requires `hosting.performance.manage`, and additionally `billing.payment.manage` when changing the
    AccelerateWP tier.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (SitePerformanceUpdate): Merge semantics — send only what changed. An absent field is
            left alone, never reset, so switching on AccelerateWP cannot silently disable LSCache.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePerformance
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
