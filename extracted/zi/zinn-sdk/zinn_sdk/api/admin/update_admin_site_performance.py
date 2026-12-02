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
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SitePerformanceUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/sites/{site_id}/performance".format(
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
) -> Response[Error | SitePerformance]:
    """Change a site's cache settings (staff).

     Turn LSCache or the Redis object cache off for one site, or adjust its cache settings. Requires
    staff + `hosting.performance.manage`, and is audit-logged as a privileged write to a customer's
    site. The change is applied to the server by the same reconciler the customer's own toggles use, so
    the two cannot disagree.

    The AccelerateWP tier is deliberately not settable here: it is a paid tier with payment-method
    gates, and a staff toggle would move entitlement without billing.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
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
) -> Error | SitePerformance | None:
    """Change a site's cache settings (staff).

     Turn LSCache or the Redis object cache off for one site, or adjust its cache settings. Requires
    staff + `hosting.performance.manage`, and is audit-logged as a privileged write to a customer's
    site. The change is applied to the server by the same reconciler the customer's own toggles use, so
    the two cannot disagree.

    The AccelerateWP tier is deliberately not settable here: it is a paid tier with payment-method
    gates, and a staff toggle would move entitlement without billing.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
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
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SitePerformanceUpdate,
) -> Response[Error | SitePerformance]:
    """Change a site's cache settings (staff).

     Turn LSCache or the Redis object cache off for one site, or adjust its cache settings. Requires
    staff + `hosting.performance.manage`, and is audit-logged as a privileged write to a customer's
    site. The change is applied to the server by the same reconciler the customer's own toggles use, so
    the two cannot disagree.

    The AccelerateWP tier is deliberately not settable here: it is a paid tier with payment-method
    gates, and a staff toggle would move entitlement without billing.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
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
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SitePerformanceUpdate,
) -> Error | SitePerformance | None:
    """Change a site's cache settings (staff).

     Turn LSCache or the Redis object cache off for one site, or adjust its cache settings. Requires
    staff + `hosting.performance.manage`, and is audit-logged as a privileged write to a customer's
    site. The change is applied to the server by the same reconciler the customer's own toggles use, so
    the two cannot disagree.

    The AccelerateWP tier is deliberately not settable here: it is a paid tier with payment-method
    gates, and a staff toggle would move entitlement without billing.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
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
        )
    ).parsed
