from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.buy_marketplace_listing_managed_sale_body import BuyMarketplaceListingManagedSaleBody
from ...models.buy_marketplace_listing_managed_sale_response_201 import BuyMarketplaceListingManagedSaleResponse201
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    listing_id: UUID,
    *,
    body: BuyMarketplaceListingManagedSaleBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/listings/{listing_id}/managed-sale".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BuyMarketplaceListingManagedSaleResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = BuyMarketplaceListingManagedSaleResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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
) -> Response[BuyMarketplaceListingManagedSaleResponse201 | Error]:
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
    body: BuyMarketplaceListingManagedSaleBody | Unset = UNSET,
) -> Response[BuyMarketplaceListingManagedSaleResponse201 | Error]:
    """Buy the managed sale for your own listing (a flat fee; our deal desk takes it from there).

     Requires `marketplace.sell` and `billing.payment.manage`.. Needs `billing.payment.manage` on the
    seller organisation. Wallet credit or a stored mandate settles it at once (201); with neither, 422
    `refusal.marketplaceManagedSale.payment` carries the order's payment step to pay in place (Q225) and
    the purchase waits — buying again for the same listing resumes it. Paid, it reaches the deal desk
    queue as a `managed_sale` case. Refunds follow the add-on refund rules; a refund closes the case.
    422 codes: `unavailable` (not launched for this organisation), `notBusiness`, `listingClosed`,
    `noPrice`, `fxUnavailable`, `dealDeskInstead`, `alreadyBought`, `declined`.

    Args:
        listing_id (UUID):
        body (BuyMarketplaceListingManagedSaleBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BuyMarketplaceListingManagedSaleResponse201 | Error]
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
    body: BuyMarketplaceListingManagedSaleBody | Unset = UNSET,
) -> BuyMarketplaceListingManagedSaleResponse201 | Error | None:
    """Buy the managed sale for your own listing (a flat fee; our deal desk takes it from there).

     Requires `marketplace.sell` and `billing.payment.manage`.. Needs `billing.payment.manage` on the
    seller organisation. Wallet credit or a stored mandate settles it at once (201); with neither, 422
    `refusal.marketplaceManagedSale.payment` carries the order's payment step to pay in place (Q225) and
    the purchase waits — buying again for the same listing resumes it. Paid, it reaches the deal desk
    queue as a `managed_sale` case. Refunds follow the add-on refund rules; a refund closes the case.
    422 codes: `unavailable` (not launched for this organisation), `notBusiness`, `listingClosed`,
    `noPrice`, `fxUnavailable`, `dealDeskInstead`, `alreadyBought`, `declined`.

    Args:
        listing_id (UUID):
        body (BuyMarketplaceListingManagedSaleBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BuyMarketplaceListingManagedSaleResponse201 | Error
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
    body: BuyMarketplaceListingManagedSaleBody | Unset = UNSET,
) -> Response[BuyMarketplaceListingManagedSaleResponse201 | Error]:
    """Buy the managed sale for your own listing (a flat fee; our deal desk takes it from there).

     Requires `marketplace.sell` and `billing.payment.manage`.. Needs `billing.payment.manage` on the
    seller organisation. Wallet credit or a stored mandate settles it at once (201); with neither, 422
    `refusal.marketplaceManagedSale.payment` carries the order's payment step to pay in place (Q225) and
    the purchase waits — buying again for the same listing resumes it. Paid, it reaches the deal desk
    queue as a `managed_sale` case. Refunds follow the add-on refund rules; a refund closes the case.
    422 codes: `unavailable` (not launched for this organisation), `notBusiness`, `listingClosed`,
    `noPrice`, `fxUnavailable`, `dealDeskInstead`, `alreadyBought`, `declined`.

    Args:
        listing_id (UUID):
        body (BuyMarketplaceListingManagedSaleBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BuyMarketplaceListingManagedSaleResponse201 | Error]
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
    body: BuyMarketplaceListingManagedSaleBody | Unset = UNSET,
) -> BuyMarketplaceListingManagedSaleResponse201 | Error | None:
    """Buy the managed sale for your own listing (a flat fee; our deal desk takes it from there).

     Requires `marketplace.sell` and `billing.payment.manage`.. Needs `billing.payment.manage` on the
    seller organisation. Wallet credit or a stored mandate settles it at once (201); with neither, 422
    `refusal.marketplaceManagedSale.payment` carries the order's payment step to pay in place (Q225) and
    the purchase waits — buying again for the same listing resumes it. Paid, it reaches the deal desk
    queue as a `managed_sale` case. Refunds follow the add-on refund rules; a refund closes the case.
    422 codes: `unavailable` (not launched for this organisation), `notBusiness`, `listingClosed`,
    `noPrice`, `fxUnavailable`, `dealDeskInstead`, `alreadyBought`, `declined`.

    Args:
        listing_id (UUID):
        body (BuyMarketplaceListingManagedSaleBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BuyMarketplaceListingManagedSaleResponse201 | Error
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
            body=body,
        )
    ).parsed
