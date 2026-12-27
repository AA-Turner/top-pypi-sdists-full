from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.act_on_marketplace_listing_offer_body import ActOnMarketplaceListingOfferBody
from ...models.act_on_marketplace_listing_offer_response_200 import ActOnMarketplaceListingOfferResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
    offer_id: UUID,
    *,
    body: ActOnMarketplaceListingOfferBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/listings/{listing_id}/offers/{offer_id}/actions".format(
            listing_id=quote(str(listing_id), safe=""),
            offer_id=quote(str(offer_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ActOnMarketplaceListingOfferResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = ActOnMarketplaceListingOfferResponse200.from_dict(response.json())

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
) -> Response[ActOnMarketplaceListingOfferResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    listing_id: UUID,
    offer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ActOnMarketplaceListingOfferBody,
) -> Response[ActOnMarketplaceListingOfferResponse200 | Error]:
    """Counter, accept, decline or withdraw an open offer (buyer or seller).

     The buyer's side requires `billing.payment.manage`, the seller's side `marketplace.sell`. The side
    that did not make the offer counters (`amount_minor`, optional `terms`, `valid_days`), accepts or
    declines it; the side that made it may withdraw it (409 `actionNotAllowed` otherwise). A countered
    offer closes and the counter becomes the open offer. A lapsed offer refuses 409 `offerExpired`; an
    answered one 409 `offerClosed`. Accepting records an agreed price and makes the letter of intent
    available — no money moves. Audited as `marketplace.offer.<action>`.

    Args:
        listing_id (UUID):
        offer_id (UUID):
        body (ActOnMarketplaceListingOfferBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActOnMarketplaceListingOfferResponse200 | Error]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        offer_id=offer_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_id: UUID,
    offer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ActOnMarketplaceListingOfferBody,
) -> ActOnMarketplaceListingOfferResponse200 | Error | None:
    """Counter, accept, decline or withdraw an open offer (buyer or seller).

     The buyer's side requires `billing.payment.manage`, the seller's side `marketplace.sell`. The side
    that did not make the offer counters (`amount_minor`, optional `terms`, `valid_days`), accepts or
    declines it; the side that made it may withdraw it (409 `actionNotAllowed` otherwise). A countered
    offer closes and the counter becomes the open offer. A lapsed offer refuses 409 `offerExpired`; an
    answered one 409 `offerClosed`. Accepting records an agreed price and makes the letter of intent
    available — no money moves. Audited as `marketplace.offer.<action>`.

    Args:
        listing_id (UUID):
        offer_id (UUID):
        body (ActOnMarketplaceListingOfferBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActOnMarketplaceListingOfferResponse200 | Error
    """

    return sync_detailed(
        listing_id=listing_id,
        offer_id=offer_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    offer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ActOnMarketplaceListingOfferBody,
) -> Response[ActOnMarketplaceListingOfferResponse200 | Error]:
    """Counter, accept, decline or withdraw an open offer (buyer or seller).

     The buyer's side requires `billing.payment.manage`, the seller's side `marketplace.sell`. The side
    that did not make the offer counters (`amount_minor`, optional `terms`, `valid_days`), accepts or
    declines it; the side that made it may withdraw it (409 `actionNotAllowed` otherwise). A countered
    offer closes and the counter becomes the open offer. A lapsed offer refuses 409 `offerExpired`; an
    answered one 409 `offerClosed`. Accepting records an agreed price and makes the letter of intent
    available — no money moves. Audited as `marketplace.offer.<action>`.

    Args:
        listing_id (UUID):
        offer_id (UUID):
        body (ActOnMarketplaceListingOfferBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActOnMarketplaceListingOfferResponse200 | Error]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        offer_id=offer_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    offer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ActOnMarketplaceListingOfferBody,
) -> ActOnMarketplaceListingOfferResponse200 | Error | None:
    """Counter, accept, decline or withdraw an open offer (buyer or seller).

     The buyer's side requires `billing.payment.manage`, the seller's side `marketplace.sell`. The side
    that did not make the offer counters (`amount_minor`, optional `terms`, `valid_days`), accepts or
    declines it; the side that made it may withdraw it (409 `actionNotAllowed` otherwise). A countered
    offer closes and the counter becomes the open offer. A lapsed offer refuses 409 `offerExpired`; an
    answered one 409 `offerClosed`. Accepting records an agreed price and makes the letter of intent
    available — no money moves. Audited as `marketplace.offer.<action>`.

    Args:
        listing_id (UUID):
        offer_id (UUID):
        body (ActOnMarketplaceListingOfferBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActOnMarketplaceListingOfferResponse200 | Error
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            offer_id=offer_id,
            client=client,
            body=body,
        )
    ).parsed
