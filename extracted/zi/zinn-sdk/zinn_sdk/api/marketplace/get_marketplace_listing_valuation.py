from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_marketplace_listing_valuation_trend import GetMarketplaceListingValuationTrend
from ...models.marketplace_valuation_estimate import MarketplaceValuationEstimate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    listing_id: UUID,
    *,
    trend: GetMarketplaceListingValuationTrend | Unset = UNSET,
    top_source_share: int | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_trend: str | Unset = UNSET
    if not isinstance(trend, Unset):
        json_trend = trend.value

    params["trend"] = json_trend

    params["top_source_share"] = top_source_share

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/listings/{listing_id}/valuation".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceValuationEstimate | None:
    if response.status_code == 200:
        response_200 = MarketplaceValuationEstimate.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceValuationEstimate]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    trend: GetMarketplaceListingValuationTrend | Unset = UNSET,
    top_source_share: int | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | MarketplaceValuationEstimate]:
    """The seller's estimate for their own listing, with every figure's basis (an estimate, not advice).

     s1014 L69 (docs/1068 Q9/Q17). The seller's own listing only (404 otherwise). Profit is the listing's
    monthly profit; a figure Zinn® read itself (Stripe payouts, GA4 visitors, fresh within the Verified
    badge's maximum age) is `verified` and raises verification coverage; typed figures are `declared`.
    `trend` and `top_source_share` are optional refinements the seller picks on the page. Also returns
    the listing `multiple`. 404 `refusal.marketplaceValuation.off` while the deal-room switch is OFF
    (unless the seller's organisation is a valuation pilot).

    Args:
        listing_id (UUID):
        trend (GetMarketplaceListingValuationTrend | Unset):
        top_source_share (int | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceValuationEstimate]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        trend=trend,
        top_source_share=top_source_share,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    trend: GetMarketplaceListingValuationTrend | Unset = UNSET,
    top_source_share: int | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | MarketplaceValuationEstimate | None:
    """The seller's estimate for their own listing, with every figure's basis (an estimate, not advice).

     s1014 L69 (docs/1068 Q9/Q17). The seller's own listing only (404 otherwise). Profit is the listing's
    monthly profit; a figure Zinn® read itself (Stripe payouts, GA4 visitors, fresh within the Verified
    badge's maximum age) is `verified` and raises verification coverage; typed figures are `declared`.
    `trend` and `top_source_share` are optional refinements the seller picks on the page. Also returns
    the listing `multiple`. 404 `refusal.marketplaceValuation.off` while the deal-room switch is OFF
    (unless the seller's organisation is a valuation pilot).

    Args:
        listing_id (UUID):
        trend (GetMarketplaceListingValuationTrend | Unset):
        top_source_share (int | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceValuationEstimate
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
        trend=trend,
        top_source_share=top_source_share,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    trend: GetMarketplaceListingValuationTrend | Unset = UNSET,
    top_source_share: int | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | MarketplaceValuationEstimate]:
    """The seller's estimate for their own listing, with every figure's basis (an estimate, not advice).

     s1014 L69 (docs/1068 Q9/Q17). The seller's own listing only (404 otherwise). Profit is the listing's
    monthly profit; a figure Zinn® read itself (Stripe payouts, GA4 visitors, fresh within the Verified
    badge's maximum age) is `verified` and raises verification coverage; typed figures are `declared`.
    `trend` and `top_source_share` are optional refinements the seller picks on the page. Also returns
    the listing `multiple`. 404 `refusal.marketplaceValuation.off` while the deal-room switch is OFF
    (unless the seller's organisation is a valuation pilot).

    Args:
        listing_id (UUID):
        trend (GetMarketplaceListingValuationTrend | Unset):
        top_source_share (int | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceValuationEstimate]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        trend=trend,
        top_source_share=top_source_share,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    trend: GetMarketplaceListingValuationTrend | Unset = UNSET,
    top_source_share: int | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | MarketplaceValuationEstimate | None:
    """The seller's estimate for their own listing, with every figure's basis (an estimate, not advice).

     s1014 L69 (docs/1068 Q9/Q17). The seller's own listing only (404 otherwise). Profit is the listing's
    monthly profit; a figure Zinn® read itself (Stripe payouts, GA4 visitors, fresh within the Verified
    badge's maximum age) is `verified` and raises verification coverage; typed figures are `declared`.
    `trend` and `top_source_share` are optional refinements the seller picks on the page. Also returns
    the listing `multiple`. 404 `refusal.marketplaceValuation.off` while the deal-room switch is OFF
    (unless the seller's organisation is a valuation pilot).

    Args:
        listing_id (UUID):
        trend (GetMarketplaceListingValuationTrend | Unset):
        top_source_share (int | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceValuationEstimate
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
            trend=trend,
            top_source_share=top_source_share,
            locale=locale,
        )
    ).parsed
