from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_listing_deal_room import MarketplaceListingDealRoom
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/listings/{listing_id}/deal-room".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceListingDealRoom | None:
    if response.status_code == 200:
        response_200 = MarketplaceListingDealRoom.from_dict(response.json())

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
) -> Response[Error | MarketplaceListingDealRoom]:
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
) -> Response[Error | MarketplaceListingDealRoom]:
    """Your business listing's deal-room choice (NDA, hidden identity) and who has signed.

     s1014 L69 (docs/1068 §6, owner Q10 + Q19). `available` is false while the switch is off or the
    listing is not a business for sale (websites, Shopify stores, Amazon FBA, Etsy shops, domains).
    `signatures` lists the buyer organisations that signed this listing's NDA. Your own listing only.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListingDealRoom]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplaceListingDealRoom | None:
    """Your business listing's deal-room choice (NDA, hidden identity) and who has signed.

     s1014 L69 (docs/1068 §6, owner Q10 + Q19). `available` is false while the switch is off or the
    listing is not a business for sale (websites, Shopify stores, Amazon FBA, Etsy shops, domains).
    `signatures` lists the buyer organisations that signed this listing's NDA. Your own listing only.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListingDealRoom
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplaceListingDealRoom]:
    """Your business listing's deal-room choice (NDA, hidden identity) and who has signed.

     s1014 L69 (docs/1068 §6, owner Q10 + Q19). `available` is false while the switch is off or the
    listing is not a business for sale (websites, Shopify stores, Amazon FBA, Etsy shops, domains).
    `signatures` lists the buyer organisations that signed this listing's NDA. Your own listing only.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListingDealRoom]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplaceListingDealRoom | None:
    """Your business listing's deal-room choice (NDA, hidden identity) and who has signed.

     s1014 L69 (docs/1068 §6, owner Q10 + Q19). `available` is false while the switch is off or the
    listing is not a business for sale (websites, Shopify stores, Amazon FBA, Etsy shops, domains).
    `signatures` lists the buyer organisations that signed this listing's NDA. Your own listing only.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListingDealRoom
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
        )
    ).parsed
