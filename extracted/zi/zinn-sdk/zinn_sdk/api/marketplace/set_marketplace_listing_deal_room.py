from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_listing_deal_room import MarketplaceListingDealRoom
from ...models.set_marketplace_listing_deal_room_body import SetMarketplaceListingDealRoomBody
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
    *,
    body: SetMarketplaceListingDealRoomBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/marketplace/listings/{listing_id}/deal-room".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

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
    body: SetMarketplaceListingDealRoomBody,
) -> Response[Error | MarketplaceListingDealRoom]:
    """Ask buyers to sign an NDA, and optionally hide the name and URL until they do.

     Requires `marketplace.sell` in the seller's organisation. `hide_identity` implies `nda_required`.
    409 `refusal.marketplaceDealRoom.switchOff` while the switch is off; 422 `notBusinessListing` for a
    listing that is not a business for sale.

    Args:
        listing_id (UUID):
        body (SetMarketplaceListingDealRoomBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListingDealRoom]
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
    body: SetMarketplaceListingDealRoomBody,
) -> Error | MarketplaceListingDealRoom | None:
    """Ask buyers to sign an NDA, and optionally hide the name and URL until they do.

     Requires `marketplace.sell` in the seller's organisation. `hide_identity` implies `nda_required`.
    409 `refusal.marketplaceDealRoom.switchOff` while the switch is off; 422 `notBusinessListing` for a
    listing that is not a business for sale.

    Args:
        listing_id (UUID):
        body (SetMarketplaceListingDealRoomBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListingDealRoom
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
    body: SetMarketplaceListingDealRoomBody,
) -> Response[Error | MarketplaceListingDealRoom]:
    """Ask buyers to sign an NDA, and optionally hide the name and URL until they do.

     Requires `marketplace.sell` in the seller's organisation. `hide_identity` implies `nda_required`.
    409 `refusal.marketplaceDealRoom.switchOff` while the switch is off; 422 `notBusinessListing` for a
    listing that is not a business for sale.

    Args:
        listing_id (UUID):
        body (SetMarketplaceListingDealRoomBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListingDealRoom]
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
    body: SetMarketplaceListingDealRoomBody,
) -> Error | MarketplaceListingDealRoom | None:
    """Ask buyers to sign an NDA, and optionally hide the name and URL until they do.

     Requires `marketplace.sell` in the seller's organisation. `hide_identity` implies `nda_required`.
    409 `refusal.marketplaceDealRoom.switchOff` while the switch is off; 422 `notBusinessListing` for a
    listing that is not a business for sale.

    Args:
        listing_id (UUID):
        body (SetMarketplaceListingDealRoomBody):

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
            body=body,
        )
    ).parsed
