from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.verify_marketplace_listing_revenue_body import VerifyMarketplaceListingRevenueBody
from ...models.verify_marketplace_listing_revenue_response_200 import VerifyMarketplaceListingRevenueResponse200
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
    *,
    body: VerifyMarketplaceListingRevenueBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/listings/{listing_id}/revenue-verification".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VerifyMarketplaceListingRevenueResponse200 | None:
    if response.status_code == 200:
        response_200 = VerifyMarketplaceListingRevenueResponse200.from_dict(response.json())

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
) -> Response[Error | VerifyMarketplaceListingRevenueResponse200]:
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
    body: VerifyMarketplaceListingRevenueBody,
) -> Response[Error | VerifyMarketplaceListingRevenueResponse200]:
    """Verify a site or store's revenue from the seller's Stripe payouts and subscriptions.

     Requires `marketplace.sell` in the seller's organisation. and (Q6), The seller of a website or store
    listing sends a Stripe RESTRICTED live key (`rk_live_…`) with Payouts set to Read (and Subscriptions
    set to Read for monthly recurring revenue). The engine reads the account's paid payouts of the last
    12 months and its active subscriptions (normalised to a month), keeps the figures in the account's
    own currency and stores two measured values stamped `by: stripe` in whole US dollars, converted at
    the marketplace's exchange rate (`stripe_payouts_12m`, `stripe_payouts_monthly_avg`), shown to
    buyers as verified with their date. ⛔ By default the key is used in this request only and is never
    stored, logged or echoed. ONLY with `keep_verified: true` (the seller's explicit opt-in) is it kept
    in Vault and re-read weekly; it is deleted on disconnect, when the listing is sold or closed, after
    two failed refreshes, or when the seller re-verifies without the opt-in. A secret key (`sk_`), a
    test key or a publishable key is refused before any call to Stripe.

    Args:
        listing_id (UUID):
        body (VerifyMarketplaceListingRevenueBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VerifyMarketplaceListingRevenueResponse200]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: VerifyMarketplaceListingRevenueBody,
) -> Error | VerifyMarketplaceListingRevenueResponse200 | None:
    """Verify a site or store's revenue from the seller's Stripe payouts and subscriptions.

     Requires `marketplace.sell` in the seller's organisation. and (Q6), The seller of a website or store
    listing sends a Stripe RESTRICTED live key (`rk_live_…`) with Payouts set to Read (and Subscriptions
    set to Read for monthly recurring revenue). The engine reads the account's paid payouts of the last
    12 months and its active subscriptions (normalised to a month), keeps the figures in the account's
    own currency and stores two measured values stamped `by: stripe` in whole US dollars, converted at
    the marketplace's exchange rate (`stripe_payouts_12m`, `stripe_payouts_monthly_avg`), shown to
    buyers as verified with their date. ⛔ By default the key is used in this request only and is never
    stored, logged or echoed. ONLY with `keep_verified: true` (the seller's explicit opt-in) is it kept
    in Vault and re-read weekly; it is deleted on disconnect, when the listing is sold or closed, after
    two failed refreshes, or when the seller re-verifies without the opt-in. A secret key (`sk_`), a
    test key or a publishable key is refused before any call to Stripe.

    Args:
        listing_id (UUID):
        body (VerifyMarketplaceListingRevenueBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VerifyMarketplaceListingRevenueResponse200
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: VerifyMarketplaceListingRevenueBody,
) -> Response[Error | VerifyMarketplaceListingRevenueResponse200]:
    """Verify a site or store's revenue from the seller's Stripe payouts and subscriptions.

     Requires `marketplace.sell` in the seller's organisation. and (Q6), The seller of a website or store
    listing sends a Stripe RESTRICTED live key (`rk_live_…`) with Payouts set to Read (and Subscriptions
    set to Read for monthly recurring revenue). The engine reads the account's paid payouts of the last
    12 months and its active subscriptions (normalised to a month), keeps the figures in the account's
    own currency and stores two measured values stamped `by: stripe` in whole US dollars, converted at
    the marketplace's exchange rate (`stripe_payouts_12m`, `stripe_payouts_monthly_avg`), shown to
    buyers as verified with their date. ⛔ By default the key is used in this request only and is never
    stored, logged or echoed. ONLY with `keep_verified: true` (the seller's explicit opt-in) is it kept
    in Vault and re-read weekly; it is deleted on disconnect, when the listing is sold or closed, after
    two failed refreshes, or when the seller re-verifies without the opt-in. A secret key (`sk_`), a
    test key or a publishable key is refused before any call to Stripe.

    Args:
        listing_id (UUID):
        body (VerifyMarketplaceListingRevenueBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VerifyMarketplaceListingRevenueResponse200]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: VerifyMarketplaceListingRevenueBody,
) -> Error | VerifyMarketplaceListingRevenueResponse200 | None:
    """Verify a site or store's revenue from the seller's Stripe payouts and subscriptions.

     Requires `marketplace.sell` in the seller's organisation. and (Q6), The seller of a website or store
    listing sends a Stripe RESTRICTED live key (`rk_live_…`) with Payouts set to Read (and Subscriptions
    set to Read for monthly recurring revenue). The engine reads the account's paid payouts of the last
    12 months and its active subscriptions (normalised to a month), keeps the figures in the account's
    own currency and stores two measured values stamped `by: stripe` in whole US dollars, converted at
    the marketplace's exchange rate (`stripe_payouts_12m`, `stripe_payouts_monthly_avg`), shown to
    buyers as verified with their date. ⛔ By default the key is used in this request only and is never
    stored, logged or echoed. ONLY with `keep_verified: true` (the seller's explicit opt-in) is it kept
    in Vault and re-read weekly; it is deleted on disconnect, when the listing is sold or closed, after
    two failed refreshes, or when the seller re-verifies without the opt-in. A secret key (`sk_`), a
    test key or a publishable key is refused before any call to Stripe.

    Args:
        listing_id (UUID):
        body (VerifyMarketplaceListingRevenueBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VerifyMarketplaceListingRevenueResponse200
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
            body=body,
        )
    ).parsed
