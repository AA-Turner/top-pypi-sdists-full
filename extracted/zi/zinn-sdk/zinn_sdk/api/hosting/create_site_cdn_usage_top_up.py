from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_usage_top_up import SiteCdnUsageTopUp
from ...models.site_cdn_usage_top_up_request import SiteCdnUsageTopUpRequest
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteCdnUsageTopUpRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/cdn/usage/top-ups".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCdnUsageTopUp | None:
    if response.status_code == 201:
        response_201 = SiteCdnUsageTopUp.from_dict(response.json())

        return response_201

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
) -> Response[Error | SiteCdnUsageTopUp]:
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
    body: SiteCdnUsageTopUpRequest,
) -> Response[Error | SiteCdnUsageTopUp]:
    """Retired — CDN top-ups are no longer sold; buy a bandwidth pack instead.

     **Retired (L854, 2026-12-23).** One-off CDN top-ups are no longer sold: every request is refused
    with 422 and the refusal key `refusal.cdnSpend.usePacks`. A monthly bandwidth pack (an
    `extra_bandwidth_*` extra bought through checkout) raises the site's CDN allowance instead and
    switches a paused CDN back on. Top-ups already confirmed this month still count until the month
    ends. The behaviour below is the retired contract, kept for reference. Paid from the organization's
    Zinn® credit — never a card charge, and nothing renews. Idempotent on `request_id`: a retry with the
    same id returns the same top-up and debits nothing more. A paused site whose new allowance covers
    its spend is switched back on in the same call. Refused (422) for a site with no allowance, an
    unknown tier, an account not in good standing, a tier too small to lift the site back under its
    allowance (`enough: false`), or credit that does not cover the price. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnUsageTopUpRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnUsageTopUp]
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
    body: SiteCdnUsageTopUpRequest,
) -> Error | SiteCdnUsageTopUp | None:
    """Retired — CDN top-ups are no longer sold; buy a bandwidth pack instead.

     **Retired (L854, 2026-12-23).** One-off CDN top-ups are no longer sold: every request is refused
    with 422 and the refusal key `refusal.cdnSpend.usePacks`. A monthly bandwidth pack (an
    `extra_bandwidth_*` extra bought through checkout) raises the site's CDN allowance instead and
    switches a paused CDN back on. Top-ups already confirmed this month still count until the month
    ends. The behaviour below is the retired contract, kept for reference. Paid from the organization's
    Zinn® credit — never a card charge, and nothing renews. Idempotent on `request_id`: a retry with the
    same id returns the same top-up and debits nothing more. A paused site whose new allowance covers
    its spend is switched back on in the same call. Refused (422) for a site with no allowance, an
    unknown tier, an account not in good standing, a tier too small to lift the site back under its
    allowance (`enough: false`), or credit that does not cover the price. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnUsageTopUpRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnUsageTopUp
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
    body: SiteCdnUsageTopUpRequest,
) -> Response[Error | SiteCdnUsageTopUp]:
    """Retired — CDN top-ups are no longer sold; buy a bandwidth pack instead.

     **Retired (L854, 2026-12-23).** One-off CDN top-ups are no longer sold: every request is refused
    with 422 and the refusal key `refusal.cdnSpend.usePacks`. A monthly bandwidth pack (an
    `extra_bandwidth_*` extra bought through checkout) raises the site's CDN allowance instead and
    switches a paused CDN back on. Top-ups already confirmed this month still count until the month
    ends. The behaviour below is the retired contract, kept for reference. Paid from the organization's
    Zinn® credit — never a card charge, and nothing renews. Idempotent on `request_id`: a retry with the
    same id returns the same top-up and debits nothing more. A paused site whose new allowance covers
    its spend is switched back on in the same call. Refused (422) for a site with no allowance, an
    unknown tier, an account not in good standing, a tier too small to lift the site back under its
    allowance (`enough: false`), or credit that does not cover the price. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnUsageTopUpRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnUsageTopUp]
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
    body: SiteCdnUsageTopUpRequest,
) -> Error | SiteCdnUsageTopUp | None:
    """Retired — CDN top-ups are no longer sold; buy a bandwidth pack instead.

     **Retired (L854, 2026-12-23).** One-off CDN top-ups are no longer sold: every request is refused
    with 422 and the refusal key `refusal.cdnSpend.usePacks`. A monthly bandwidth pack (an
    `extra_bandwidth_*` extra bought through checkout) raises the site's CDN allowance instead and
    switches a paused CDN back on. Top-ups already confirmed this month still count until the month
    ends. The behaviour below is the retired contract, kept for reference. Paid from the organization's
    Zinn® credit — never a card charge, and nothing renews. Idempotent on `request_id`: a retry with the
    same id returns the same top-up and debits nothing more. A paused site whose new allowance covers
    its spend is switched back on in the same call. Refused (422) for a site with no allowance, an
    unknown tier, an account not in good standing, a tier too small to lift the site back under its
    allowance (`enough: false`), or credit that does not cover the price. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnUsageTopUpRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnUsageTopUp
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
