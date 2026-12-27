from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.start_marketplace_listing_traffic_connect_response_200 import (
    StartMarketplaceListingTrafficConnectResponse200,
)
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/listings/{listing_id}/traffic-verification/connect".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StartMarketplaceListingTrafficConnectResponse200 | None:
    if response.status_code == 200:
        response_200 = StartMarketplaceListingTrafficConnectResponse200.from_dict(response.json())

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
) -> Response[Error | StartMarketplaceListingTrafficConnectResponse200]:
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
) -> Response[Error | StartMarketplaceListingTrafficConnectResponse200]:
    """Start connecting Google Analytics (GA4) to your listing.

     Requires `marketplace.sell` in the seller's organisation. Returns Google's consent URL (scope
    `analytics.readonly`, offline access) with a signed state naming the listing, your organisation and
    you; it expires in ten minutes. The listing must be for a site (it has a domain to match). ⚠️ Google
    allows 100 users of an unverified app's sensitive scope until its consent screen is verified.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartMarketplaceListingTrafficConnectResponse200]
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
) -> Error | StartMarketplaceListingTrafficConnectResponse200 | None:
    """Start connecting Google Analytics (GA4) to your listing.

     Requires `marketplace.sell` in the seller's organisation. Returns Google's consent URL (scope
    `analytics.readonly`, offline access) with a signed state naming the listing, your organisation and
    you; it expires in ten minutes. The listing must be for a site (it has a domain to match). ⚠️ Google
    allows 100 users of an unverified app's sensitive scope until its consent screen is verified.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartMarketplaceListingTrafficConnectResponse200
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StartMarketplaceListingTrafficConnectResponse200]:
    """Start connecting Google Analytics (GA4) to your listing.

     Requires `marketplace.sell` in the seller's organisation. Returns Google's consent URL (scope
    `analytics.readonly`, offline access) with a signed state naming the listing, your organisation and
    you; it expires in ten minutes. The listing must be for a site (it has a domain to match). ⚠️ Google
    allows 100 users of an unverified app's sensitive scope until its consent screen is verified.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartMarketplaceListingTrafficConnectResponse200]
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
) -> Error | StartMarketplaceListingTrafficConnectResponse200 | None:
    """Start connecting Google Analytics (GA4) to your listing.

     Requires `marketplace.sell` in the seller's organisation. Returns Google's consent URL (scope
    `analytics.readonly`, offline access) with a signed state naming the listing, your organisation and
    you; it expires in ten minutes. The listing must be for a site (it has a domain to match). ⚠️ Google
    allows 100 users of an unverified app's sensitive scope until its consent screen is verified.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartMarketplaceListingTrafficConnectResponse200
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
        )
    ).parsed
