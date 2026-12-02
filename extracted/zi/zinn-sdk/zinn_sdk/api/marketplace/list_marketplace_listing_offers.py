from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_marketplace_listing_offers_response_200 import ListMarketplaceListingOffersResponse200
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/listings/{listing_id}/offers".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListMarketplaceListingOffersResponse200 | None:
    if response.status_code == 200:
        response_200 = ListMarketplaceListingOffersResponse200.from_dict(response.json())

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
) -> Response[Error | ListMarketplaceListingOffersResponse200]:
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
) -> Response[Error | ListMarketplaceListingOffersResponse200]:
    """Your organisation's offers on a listing, and whether you may make one (buyer).

     s1014 L69 (docs/1068 §8, Q13). A live listing. `available` is false while the deal-room switch is
    off or the seller does not ask for an NDA; `nda_signed` says whether your organisation signed it (an
    offer needs it). Amounts are integer minor units of `currency`.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListMarketplaceListingOffersResponse200]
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
) -> Error | ListMarketplaceListingOffersResponse200 | None:
    """Your organisation's offers on a listing, and whether you may make one (buyer).

     s1014 L69 (docs/1068 §8, Q13). A live listing. `available` is false while the deal-room switch is
    off or the seller does not ask for an NDA; `nda_signed` says whether your organisation signed it (an
    offer needs it). Amounts are integer minor units of `currency`.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListMarketplaceListingOffersResponse200
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListMarketplaceListingOffersResponse200]:
    """Your organisation's offers on a listing, and whether you may make one (buyer).

     s1014 L69 (docs/1068 §8, Q13). A live listing. `available` is false while the deal-room switch is
    off or the seller does not ask for an NDA; `nda_signed` says whether your organisation signed it (an
    offer needs it). Amounts are integer minor units of `currency`.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListMarketplaceListingOffersResponse200]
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
) -> Error | ListMarketplaceListingOffersResponse200 | None:
    """Your organisation's offers on a listing, and whether you may make one (buyer).

     s1014 L69 (docs/1068 §8, Q13). A live listing. `available` is false while the deal-room switch is
    off or the seller does not ask for an NDA; `nda_signed` says whether your organisation signed it (an
    offer needs it). Amounts are integer minor units of `currency`.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListMarketplaceListingOffersResponse200
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
        )
    ).parsed
