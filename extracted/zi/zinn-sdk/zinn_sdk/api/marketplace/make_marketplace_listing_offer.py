from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.make_marketplace_listing_offer_body import MakeMarketplaceListingOfferBody
from ...models.make_marketplace_listing_offer_response_201 import MakeMarketplaceListingOfferResponse201
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
    *,
    body: MakeMarketplaceListingOfferBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/listings/{listing_id}/offers".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MakeMarketplaceListingOfferResponse201 | None:
    if response.status_code == 201:
        response_201 = MakeMarketplaceListingOfferResponse201.from_dict(response.json())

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
) -> Response[Error | MakeMarketplaceListingOfferResponse201]:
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
    body: MakeMarketplaceListingOfferBody,
) -> Response[Error | MakeMarketplaceListingOfferResponse201]:
    """Make an offer on a business listing (buyer).

     Requires `billing.payment.manage` in your organisation. Needs the listing's NDA signed by your
    organisation (403 `ndaRequired`). One open offer per organisation per listing (409
    `offerAlreadyOpen`). `amount_minor` is a positive integer in the listing's currency — a float is
    refused. `valid_days` 1-30, default 7; an expiry timer marks the offer expired when it lapses.
    Audited as `marketplace.offer.made`. No money moves. New business here has moved to Zinn Hub®: `422`
    with detail code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`,
    with no address, for a branded reseller's client).

    Args:
        listing_id (UUID):
        body (MakeMarketplaceListingOfferBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MakeMarketplaceListingOfferResponse201]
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
    body: MakeMarketplaceListingOfferBody,
) -> Error | MakeMarketplaceListingOfferResponse201 | None:
    """Make an offer on a business listing (buyer).

     Requires `billing.payment.manage` in your organisation. Needs the listing's NDA signed by your
    organisation (403 `ndaRequired`). One open offer per organisation per listing (409
    `offerAlreadyOpen`). `amount_minor` is a positive integer in the listing's currency — a float is
    refused. `valid_days` 1-30, default 7; an expiry timer marks the offer expired when it lapses.
    Audited as `marketplace.offer.made`. No money moves. New business here has moved to Zinn Hub®: `422`
    with detail code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`,
    with no address, for a branded reseller's client).

    Args:
        listing_id (UUID):
        body (MakeMarketplaceListingOfferBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MakeMarketplaceListingOfferResponse201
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
    body: MakeMarketplaceListingOfferBody,
) -> Response[Error | MakeMarketplaceListingOfferResponse201]:
    """Make an offer on a business listing (buyer).

     Requires `billing.payment.manage` in your organisation. Needs the listing's NDA signed by your
    organisation (403 `ndaRequired`). One open offer per organisation per listing (409
    `offerAlreadyOpen`). `amount_minor` is a positive integer in the listing's currency — a float is
    refused. `valid_days` 1-30, default 7; an expiry timer marks the offer expired when it lapses.
    Audited as `marketplace.offer.made`. No money moves. New business here has moved to Zinn Hub®: `422`
    with detail code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`,
    with no address, for a branded reseller's client).

    Args:
        listing_id (UUID):
        body (MakeMarketplaceListingOfferBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MakeMarketplaceListingOfferResponse201]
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
    body: MakeMarketplaceListingOfferBody,
) -> Error | MakeMarketplaceListingOfferResponse201 | None:
    """Make an offer on a business listing (buyer).

     Requires `billing.payment.manage` in your organisation. Needs the listing's NDA signed by your
    organisation (403 `ndaRequired`). One open offer per organisation per listing (409
    `offerAlreadyOpen`). `amount_minor` is a positive integer in the listing's currency — a float is
    refused. `valid_days` 1-30, default 7; an expiry timer marks the offer expired when it lapses.
    Audited as `marketplace.offer.made`. No money moves. New business here has moved to Zinn Hub®: `422`
    with detail code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`,
    with no address, for a branded reseller's client).

    Args:
        listing_id (UUID):
        body (MakeMarketplaceListingOfferBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MakeMarketplaceListingOfferResponse201
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
            body=body,
        )
    ).parsed
