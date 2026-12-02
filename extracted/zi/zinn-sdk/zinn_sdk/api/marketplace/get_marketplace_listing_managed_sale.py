from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_managed_sale_state import MarketplaceManagedSaleState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    listing_id: UUID,
    *,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/listings/{listing_id}/managed-sale".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceManagedSaleState | None:
    if response.status_code == 200:
        response_200 = MarketplaceManagedSaleState.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceManagedSaleState]:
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
    currency: str | Unset = UNSET,
) -> Response[Error | MarketplaceManagedSaleState]:
    """The managed-sale add-on for your own listing — offered, its price, whether this listing qualifies.

     s1014 L69 (docs/1068 §9e, owner 2026-10-20). Our deal desk runs the sale for a flat fee per sale
    (the catalogue row `marketplace_managed_sale`, USD 499 converted to the caller's currency like every
    add-on). Only for a business listing (website, Shopify store, Amazon FBA business, Etsy shop) whose
    asking price (its dearest package) is UNDER `deal_desk_from_usd_minor` (default USD 100,000); at or
    above it the free deal desk helps instead (`reason: dealDeskInstead`). The seller's own listing only
    (404 otherwise).

    Args:
        listing_id (UUID):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceManagedSaleState]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> Error | MarketplaceManagedSaleState | None:
    """The managed-sale add-on for your own listing — offered, its price, whether this listing qualifies.

     s1014 L69 (docs/1068 §9e, owner 2026-10-20). Our deal desk runs the sale for a flat fee per sale
    (the catalogue row `marketplace_managed_sale`, USD 499 converted to the caller's currency like every
    add-on). Only for a business listing (website, Shopify store, Amazon FBA business, Etsy shop) whose
    asking price (its dearest package) is UNDER `deal_desk_from_usd_minor` (default USD 100,000); at or
    above it the free deal desk helps instead (`reason: dealDeskInstead`). The seller's own listing only
    (404 otherwise).

    Args:
        listing_id (UUID):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceManagedSaleState
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> Response[Error | MarketplaceManagedSaleState]:
    """The managed-sale add-on for your own listing — offered, its price, whether this listing qualifies.

     s1014 L69 (docs/1068 §9e, owner 2026-10-20). Our deal desk runs the sale for a flat fee per sale
    (the catalogue row `marketplace_managed_sale`, USD 499 converted to the caller's currency like every
    add-on). Only for a business listing (website, Shopify store, Amazon FBA business, Etsy shop) whose
    asking price (its dearest package) is UNDER `deal_desk_from_usd_minor` (default USD 100,000); at or
    above it the free deal desk helps instead (`reason: dealDeskInstead`). The seller's own listing only
    (404 otherwise).

    Args:
        listing_id (UUID):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceManagedSaleState]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> Error | MarketplaceManagedSaleState | None:
    """The managed-sale add-on for your own listing — offered, its price, whether this listing qualifies.

     s1014 L69 (docs/1068 §9e, owner 2026-10-20). Our deal desk runs the sale for a flat fee per sale
    (the catalogue row `marketplace_managed_sale`, USD 499 converted to the caller's currency like every
    add-on). Only for a business listing (website, Shopify store, Amazon FBA business, Etsy shop) whose
    asking price (its dearest package) is UNDER `deal_desk_from_usd_minor` (default USD 100,000); at or
    above it the free deal desk helps instead (`reason: dealDeskInstead`). The seller's own listing only
    (404 otherwise).

    Args:
        listing_id (UUID):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceManagedSaleState
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
            currency=currency,
        )
    ).parsed
